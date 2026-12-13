from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.db.models.signals import post_delete
from django.test import Client, TestCase, override_settings
from django.urls import NoReverseMatch, reverse

from core.access import AUDIT_CLEANER_USERNAME, can_clear_audit
from core.audit_maintenance import clear_audit_logs
from core.models import AuditLog, MeasurementValidation, UserFactoryAccess
from . import test_factory_access_and_reviews as fixtures


class AuditMaintenanceTests(TestCase):
    measurement = fixtures.FactoryAccessTests.__dict__['measurement']

    @classmethod
    def setUpTestData(cls):
        fixtures.FactoryAccessTests.setUpTestData.__func__(cls)
        # Esta classe testa a política nominal existente, com um usuário sintético.
        # As demais suítes mantêm o administrador genérico de demonstração.
        cls.owner.username = AUDIT_CLEANER_USERNAME
        cls.owner.save(update_fields=['username'])
        cls.other_admin = get_user_model().objects.create_user('outro_admin', is_staff=True, is_superuser=True)
        UserFactoryAccess.objects.create(user=cls.other_admin, can_view_all=True, can_edit_all=True, can_validate=True)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.settings_override = override_settings(BASE_DIR=Path(self.directory.name))
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        self.first = AuditLog.objects.create(user=self.owner, action='CREATE', entity='FieldMeasurement',
            entity_id=str(self.ma.pk), detail='Aferição local', after={'factory':self.a.pk})
        self.second = AuditLog.objects.create(user=self.owner, action='CREATE', entity='FieldMeasurement',
            entity_id=str(self.mb.pk), detail='Aferição externa', after={'factory':self.b.pk})

    def preview(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('audit_clear'))
        self.assertEqual(response.status_code, 200)
        return {'scope_token': response.context['form']['scope_token'].value(),
                'confirmation': 'LIMPAR AUDITORIA'}

    def business_snapshot(self):
        return {model._meta.label: list(model._base_manager.order_by('pk').values())
                for model in apps.get_app_config('core').get_models(include_auto_created=True)
                if model is not AuditLog}

    def test_only_demo_admin_has_button_and_server_permission_even_if_other_user_is_superuser(self):
        for account in [self.reader, self.local, self.other_admin]:
            self.client.force_login(account)
            self.assertFalse(can_clear_audit(account))
            self.assertNotContains(self.client.get(reverse('audit_list')), 'Limpar auditoria')
            self.assertEqual(self.client.get(reverse('audit_clear')).status_code, 403)
            self.assertEqual(self.client.post(reverse('audit_clear'), {'confirmation': 'LIMPAR AUDITORIA'}).status_code, 403)
            with self.assertRaises(PermissionDenied):
                clear_audit_logs(account, through_id=self.second.pk)
        self.client.force_login(self.owner)
        self.assertTrue(can_clear_audit(self.owner))
        self.assertContains(self.client.get(reverse('audit_list')), 'Limpar auditoria')
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_primary_name_without_global_rights_does_not_grant_cleanup(self):
        UserFactoryAccess.objects.filter(user=self.owner).update(can_edit_all=False)
        self.owner.refresh_from_db()
        self.assertFalse(can_clear_audit(self.owner))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('audit_clear')).status_code, 403)
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_service_rechecks_current_account_instead_of_trusting_cached_credentials(self):
        self.assertTrue(can_clear_audit(self.owner))
        get_user_model().objects.filter(pk=self.owner.pk).update(is_active=False)
        with self.assertRaises(PermissionDenied):
            clear_audit_logs(self.owner, through_id=self.second.pk)
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_anonymous_cannot_preview_or_clear(self):
        self.assertEqual(self.client.get(reverse('audit_clear')).status_code, 302)
        self.assertEqual(self.client.post(reverse('audit_clear'), {'confirmation': 'LIMPAR AUDITORIA'}).status_code, 302)
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_preview_is_read_only_and_explicit_confirmation_is_required(self):
        data = self.preview()
        self.assertEqual(AuditLog.objects.count(), 2)
        for changed in [{'confirmation': ''}, {'confirmation': 'LIMPAR'}]:
            response = self.client.post(reverse('audit_clear'), {**data, **changed})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(AuditLog.objects.count(), 2)
        self.assertFalse(list(Path(self.directory.name).rglob('*.jsonl')))

    def test_csrf_required(self):
        data = self.preview()
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(reverse('audit_clear'), data).status_code, 403)
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_tampered_wrong_user_profile_instance_and_expired_tokens_cannot_clear(self):
        data = self.preview()
        original = signing.loads(data['scope_token'], salt='gestao-tempos:audit-clear')
        bad_tokens = [data['scope_token'] + 'tampered']
        for key, value in [('user', self.other_admin.pk), ('profile', 'INVALID'),
                           ('signature', 'other-instance'), ('through_id', -1), ('through_id', True)]:
            bad_tokens.append(signing.dumps({**original, key: value}, salt='gestao-tempos:audit-clear'))
        for token in bad_tokens:
            response = self.client.post(reverse('audit_clear'), {**data, 'scope_token': token})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(AuditLog.objects.count(), 2)
        now = time.time()
        with patch('django.core.signing.time.time', return_value=now + 905):
            self.assertEqual(self.client.post(reverse('audit_clear'), data).status_code, 200)
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_cleanup_physically_deletes_history_without_backup_or_receipt_and_keeps_business_data(self):
        MeasurementValidation.objects.create(measurement=self.ma, analyzed_route=self.ra,
            result='ADEQUATE', diagnosis='Original', validated_by=self.owner)
        before = self.business_snapshot()
        data = self.preview()
        response = self.client.post(reverse('audit_clear'), data)
        self.assertRedirects(response, reverse('audit_list'))
        self.assertEqual(AuditLog.objects.count(), 0)
        self.assertEqual(self.business_snapshot(), before)
        self.assertFalse(list(Path(self.directory.name).rglob('*.jsonl')))
        history = self.client.get(reverse('audit_list'))
        self.assertContains(history, 'Nenhum registro de auditoria encontrado.')
        self.assertEqual(history.context['page_obj'].paginator.count, 0)
        self.assertNotContains(history, 'Aferição local')
        self.assertNotContains(history, 'Aferição externa')
        self.assertNotContains(history, 'Baixar cópia anterior')
        self.assertNotContains(history, 'Cópia da auditoria anterior preservada.')

    def test_cleanup_removes_old_cleanup_receipts_too(self):
        AuditLog.objects.create(user=self.owner, action='DELETE', entity='AuditLog', entity_id='legacy',
            detail='Limpeza anterior', after={'operation': 'audit_cleanup', 'backup_file': 'old.jsonl'})
        self.client.post(reverse('audit_clear'), self.preview())
        self.assertFalse(AuditLog.objects.exists())

    def test_new_events_after_preview_survive_and_replaying_confirmation_is_no_op(self):
        data = self.preview()
        new = AuditLog.objects.create(user=self.local, action='UPDATE', entity='Factory',
            entity_id=str(self.a.pk), detail='Evento novo')
        self.assertEqual(self.client.post(reverse('audit_clear'), data).status_code, 302)
        self.assertEqual(list(AuditLog.objects.values_list('pk', flat=True)), [new.pk])
        self.assertEqual(self.client.post(reverse('audit_clear'), data).status_code, 302)
        self.assertEqual(list(AuditLog.objects.values_list('pk', flat=True)), [new.pk])
        self.assertFalse(list(Path(self.directory.name).rglob('*.jsonl')))

    def test_cleanup_does_not_depend_on_writable_backup_directories(self):
        data = self.preview()
        with patch.object(Path, 'mkdir', side_effect=OSError('Sem permissão para criar pasta')):
            response = self.client.post(reverse('audit_clear'), data)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(AuditLog.objects.exists())
        self.assertFalse(list(Path(self.directory.name).rglob('*.jsonl')))

    def test_database_failure_rolls_back_record_removal(self):
        data = self.preview()

        def fail_after_delete(sender, instance, **kwargs):
            raise DatabaseError('Falha durante a exclusão')

        post_delete.connect(fail_after_delete, sender=AuditLog, weak=False)
        try:
            response = self.client.post(reverse('audit_clear'), data)
        finally:
            post_delete.disconnect(fail_after_delete, sender=AuditLog)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Nenhum registro foi removido')
        self.assertEqual(AuditLog.objects.count(), 2)
        self.assertTrue(AuditLog.objects.filter(pk=self.first.pk).exists())
        self.assertFalse(list(Path(self.directory.name).rglob('*.jsonl')))

    def test_legacy_backup_notice_and_download_route_are_removed(self):
        filename = 'auditoria-20261027-151052-835398-3317f1c60e344c7d9bca03093df7b060.jsonl'
        legacy = Path(self.directory.name) / 'backups' / 'test' / 'auditoria' / filename
        legacy.parent.mkdir(parents=True)
        legacy.write_text('Cópia criada antes desta melhoria', encoding='utf-8')
        self.client.force_login(self.owner)
        history = self.client.get(reverse('audit_list'), {'backup': filename})
        self.assertNotContains(history, 'Baixar cópia anterior')
        self.assertNotContains(history, 'Cópia da auditoria anterior preservada.')
        self.assertEqual(self.client.get('/auditoria/copias/' + filename + '/').status_code, 404)
        with self.assertRaises(NoReverseMatch):
            reverse('audit_backup_download', args=[filename])
        self.assertTrue(legacy.is_file())

    def test_selected_factory_does_not_silently_limit_cleanup_and_form_warns_global_scope(self):
        self.client.force_login(self.owner)
        self.client.post(reverse('select_global_factory'), {'factory': self.a.pk})
        response = self.client.get(reverse('audit_clear'))
        self.assertEqual(response.context['records_count'], 2)
        self.assertContains(response, 'todas as fábricas')
        data = {'scope_token': response.context['form']['scope_token'].value(), 'confirmation': 'LIMPAR AUDITORIA'}
        self.client.post(reverse('audit_clear'), data)
        self.assertFalse(AuditLog.objects.exists())

    def test_empty_history_does_not_create_a_cleanup_record(self):
        clear_audit_logs(self.owner, through_id=self.second.pk)
        result = clear_audit_logs(self.owner, through_id=self.second.pk)
        self.assertEqual(result, {'removed_count': 0})
        self.assertFalse(AuditLog.objects.exists())
        self.client.force_login(self.owner)
        response = self.client.get(reverse('audit_clear'))
        self.assertEqual(response.context['records_count'], 0)
        self.assertNotContains(response, 'Confirmar limpeza da auditoria')

    def test_assistant_only_primary_receives_cleanup_link_and_never_executes_it(self):
        for account, expected in [(self.owner, True), (self.other_admin, False), (self.reader, False)]:
            self.client.force_login(account)
            response = self.client.get(reverse('system_assistant'), {'q': 'Como limpar auditoria?'})
            self.assertEqual(response.status_code, 200)
            present = any(source['id'] == 'clear-audit' for source in response.json()['sources'])
            self.assertEqual(present, expected)
            if expected:
                self.assertNotIn('Uma cópia anterior é salva', response.json()['answer'])
            self.assertEqual(AuditLog.objects.count(), 2)
