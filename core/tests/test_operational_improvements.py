from importlib import import_module
import secrets
from types import SimpleNamespace

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase
from django.urls import reverse, resolve

from core.access import policy_for
from core.models import AuditLog, FieldMeasurement, MeasurementValidation, UserFactoryAccess
from core.services import delete_measurement
from .test_factory_access_and_reviews import FactoryAccessTests


class OperationalImprovementsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        FactoryAccessTests.setUpTestData.__func__(cls)
    login = FactoryAccessTests.login
    payload = FactoryAccessTests.payload
    measurement = FactoryAccessTests.__dict__['measurement']

    def test_total_counter_includes_every_status_and_updates_after_creation(self):
        self.login(self.owner)
        self.measurement('DRAFT',self.ia,self.a,self.ra,0,status='DRAFT')
        self.measurement('VALIDATED',self.ia,self.a,self.ra,0,status='VALIDATED')
        data=self.client.get(reverse('navigation_counters')).json()
        self.assertEqual(data['counts']['measurements'],4)
        self.client.post(reverse('measurement_create'),self.payload())
        response=self.client.get(reverse('measurement_list'))
        self.assertEqual(response.context['nav_measurement_count'],5)
        self.assertEqual(response.context['nav_pending_measurements'],2)
        self.assertEqual(self.client.get(reverse('navigation_counters')).json()['counts']['measurements'],5)

    def test_review_counter_is_pending_pairs_and_scoped_without_global_alert(self):
        self.login(self.local)
        dashboard=self.client.get(reverse('dashboard'))
        summary=self.client.get(reverse('measurement_reviews')).context['review_summary']
        self.assertEqual(dashboard.context['nav_review_count'],summary['never']+summary['overdue'])
        self.assertEqual(dashboard.context['nav_review_count'],2)
        self.assertContains(dashboard,'data-nav-counter="reviews"')
        self.assertNotContains(dashboard,'review-notice')
        self.assertEqual(self.client.get(reverse('navigation_counters')).json()['counts']['measurements'],1)

    def test_delete_get_has_confirmation_without_mutation(self):
        self.login(self.owner)
        detail=self.client.get(reverse('measurement_detail',args=[self.ma.pk]))
        self.assertContains(detail,'Excluir aferição')
        response=self.client.get(reverse('measurement_delete',args=[self.ma.pk]))
        self.assertContains(response,'Confirmar exclusão')
        self.assertTrue(FieldMeasurement.objects.filter(pk=self.ma.pk).exists())

    def test_delete_requires_reason_and_explicit_confirmation(self):
        self.login(self.owner)
        for payload in [{},{'confirm':'on'},{'reason':'Duplicada'},{'reason':'x','confirm':'on'}]:
            self.assertEqual(self.client.post(reverse('measurement_delete',args=[self.ma.pk]),payload).status_code,200)
            self.assertTrue(FieldMeasurement.objects.filter(pk=self.ma.pk).exists())

    def test_local_admin_can_delete_own_measurement_and_audit_keeps_evidence(self):
        self.login(self.local)
        response=self.client.post(reverse('measurement_delete',args=[self.ma.pk]),{'reason':'Registro duplicado','confirm':'on'})
        self.assertRedirects(response,reverse('measurement_list'))
        self.assertFalse(FieldMeasurement.objects.filter(pk=self.ma.pk).exists())
        kept=FieldMeasurement.all_objects.get(pk=self.ma.pk)
        self.assertEqual(kept.deleted_by_id,self.local.pk)
        self.assertEqual(kept.steps.count(),1)
        audit=AuditLog.objects.get(action='DELETE_LOGICAL',entity_id=str(self.ma.pk))
        self.assertEqual(audit.reason,'Registro duplicado')
        self.assertContains(self.client.get(reverse('audit_list')),'Registro duplicado')
        self.assertEqual(self.client.get(reverse('measurement_detail',args=[self.ma.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('dashboard')).context['measurement_count'],0)

    def test_delete_validated_measurement_preserves_validation_and_reopens_coverage(self):
        self.ma.status='VALIDATED';self.ma.save(update_fields=['status'])
        validation=MeasurementValidation.objects.create(measurement=self.ma,analyzed_route=self.ra,result='ADEQUATE',diagnosis='Original',validated_by=self.owner)
        delete_measurement(self.ma,self.owner,'Lançamento incorreto')
        self.assertTrue(MeasurementValidation.objects.filter(pk=validation.pk).exists())
        self.login(self.local)
        reviews=self.client.get(reverse('measurement_reviews'),{'status':'all'})
        row=next(r for r in reviews.context['page_obj'] if r.catalogitem_id==self.ia.pk)
        self.assertEqual(row.priority,0)
        self.assertEqual(reviews.context['nav_review_count'],2)
        self.assertEqual(self.client.get(reverse('analytics')).context['records_count'],0)
        items={item.pk:item for item in self.client.get(reverse('item_list')).context['page_obj']}
        self.assertEqual(items[self.ia.pk].measurement_count,0)

    def test_delete_latest_measurement_falls_back_to_previous_review_date(self):
        newer=self.measurement('NEW',self.ia,self.a,self.ra,1)
        delete_measurement(newer,self.owner,'Duplicação da aferição')
        self.login(self.local)
        rows=self.client.get(reverse('measurement_reviews'),{'status':'all'}).context['page_obj']
        row=next(r for r in rows if r.catalogitem_id==self.ia.pk)
        self.assertEqual(row.last_measurement_id,self.ma.pk)
        self.assertEqual(row.priority,1)

    def test_delete_other_factory_is_blocked_even_with_legacy_global_read(self):
        self.login(all_factories=True)
        self.assertEqual(self.client.post(reverse('measurement_delete',args=[self.mb.pk]),{'reason':'Tentativa externa','confirm':'on'}).status_code,403)
        self.assertTrue(FieldMeasurement.objects.filter(pk=self.mb.pk).exists())

    def test_delete_requires_csrf(self):
        client=Client(enforce_csrf_checks=True);client.force_login(self.owner)
        self.assertEqual(client.post(reverse('measurement_delete',args=[self.ma.pk]),{'reason':'Duplicada','confirm':'on'}).status_code,403)
        self.assertTrue(FieldMeasurement.objects.filter(pk=self.ma.pk).exists())

    def test_deleted_measurement_not_in_search_or_feed_or_assistant(self):
        delete_measurement(self.ma,self.owner,'Excluir registro duplicado')
        self.login(self.owner)
        self.assertEqual(self.client.get(reverse('measurement_list')).context['page_obj'].paginator.count,1)
        self.assertNotIn(self.ma.number,[r['number'] for r in self.client.get(reverse('dashboard_feed_api',args=['measurements'])).json()['results']])
        from core.assistant import live_results
        response=self.client.get(reverse('system_assistant'),{'q':'LOCAL'})
        self.assertFalse(any(r['kind']=='Aferição' and r['url']==reverse('measurement_detail',args=[self.ma.pk]) for r in response.json()['results']))

    def test_user_form_sets_unit_role_and_ignores_forged_legacy_flags(self):
        self.login(self.owner)
        response=self.client.post(reverse('access_create'),{'username':'UNIT-ADMIN','active':'on','new_password':secrets.token_urlsafe(18),
            'factory':self.a.pk,'access_scope':'UNIT','can_view_all':'on','can_edit_all':'on','can_validate':'on'})
        self.assertEqual(response.status_code,302)
        user=get_user_model().objects.get(username='UNIT-ADMIN');p=policy_for(user)
        self.assertFalse(p.can_view_all);self.assertFalse(p.can_edit_all);self.assertTrue(p.can_validate)
        self.assertFalse(user.is_superuser)
        self.login(user)
        self.assertEqual(self.client.get(reverse('measurement_detail',args=[self.mb.pk])).status_code,404)
        self.assertEqual(self.client.post(reverse('select_global_factory'),{'factory':'ALL'}).status_code,403)

    def test_unit_role_requires_unit_and_general_role_does_not(self):
        self.login(self.owner)
        data={'username':'ROLE-ADMIN','active':'on','new_password':secrets.token_urlsafe(18),'access_scope':'UNIT'}
        response=self.client.post(reverse('access_create'),data)
        self.assertIn('factory',response.context['form'].errors)
        data['access_scope']='ALL'
        self.assertEqual(self.client.post(reverse('access_create'),data).status_code,302)
        user=get_user_model().objects.get(username='ROLE-ADMIN')
        self.assertTrue(policy_for(user).can_edit_all);self.assertTrue(user.is_superuser)

    def test_migration_applies_current_named_roles_and_preserves_password_and_history(self):
        digest=self.reader.password;pk=self.reader.pk
        migration=import_module('core.migrations.0005_operational_admins_and_measurement_deletion')
        migration.prepare_operational_admins(apps, SimpleNamespace(connection=connection))
        migration.prepare_operational_admins(apps, SimpleNamespace(connection=connection))
        self.reader.refresh_from_db()
        self.assertEqual(self.reader.pk,pk);self.assertEqual(self.reader.password,digest)
        self.assertFalse(policy_for(self.reader).can_view_all)
        self.assertEqual(policy_for(self.reader).factory_id,self.a.pk)
        self.assertTrue(policy_for(self.reader).can_validate)
        self.assertEqual(FieldMeasurement.all_objects.count(),2)
        self.login(self.reader)
        self.assertEqual(self.client.get(reverse('measurement_detail',args=[self.mb.pk])).status_code,404)
        self.assertEqual(self.client.post(reverse('select_global_factory'),{'factory':'ALL'}).status_code,403)

    def test_admin_interface_has_two_profiles_and_informational_governance_cards(self):
        self.login(self.owner)
        response=self.client.get(reverse('access_create'))
        self.assertContains(response,'Administrador da unidade');self.assertContains(response,'Administrador geral')
        self.assertNotContains(response,'name="can_view_all"');self.assertNotContains(response,'name="can_validate"')
        admin=self.client.get(reverse('administration'))
        self.assertContains(admin,'Configurar perfis de acesso')
        self.assertContains(admin,'>Configurar perfis de acesso</a>',count=1)
        self.assertNotContains(admin,'<a href="/admin/auth/user/"><span>Controle')
        self.assertNotContains(admin,'<a href="/admin/"><span>Configurações')

    def test_assistant_requires_authentication_and_bounds_query(self):
        self.assertEqual(self.client.get(reverse('system_assistant'),{'q':'aferição'}).status_code,302)
        self.login(self.local)
        for query in ['', 'a', 'x'*301]:
            self.assertEqual(self.client.get(reverse('system_assistant'),{'q':query}).status_code,400)

    def test_assistant_retrieves_guidance_with_real_links_and_no_mutation(self):
        self.login(self.local)
        before=FieldMeasurement.all_objects.count()
        response=self.client.get(reverse('system_assistant'),{'q':'Como deletar uma aferição?'})
        data=response.json()
        self.assertIn('Excluir aferição',data['answer'])
        self.assertEqual(data['sources'][0]['id'],'delete-measurement')
        for source in data['sources']:
            self.assertTrue(source['url'].startswith('/'));resolve(source['url'].split('?')[0])
        self.assertEqual(FieldMeasurement.all_objects.count(),before)

    def test_assistant_data_search_respects_profile_and_current_multi_selection(self):
        self.login(self.local)
        data=self.client.get(reverse('system_assistant'),{'q':'MATERIAL-EXTERNO'}).json()
        self.assertEqual(data['results'],[])
        self.assertNotIn('EXTERNA',str(data))
        own=self.client.get(reverse('system_assistant'),{'q':'MATERIAL-LOCAL'}).json()
        self.assertTrue(any(r['kind']=='Material' for r in own['results']))
        self.login(self.owner)
        self.client.post(reverse('select_global_factory'),{'factory':self.a.pk})
        self.assertEqual(self.client.get(reverse('system_assistant'),{'q':'MATERIAL-EXTERNO'}).json()['results'],[])
        self.client.post(reverse('select_global_factory'),{'factory':[self.a.pk,self.b.pk]})
        self.assertTrue(self.client.get(reverse('system_assistant'),{'q':'MATERIAL-EXTERNO'}).json()['results'])

    def test_assistant_live_statistics_not_stale_and_exclude_deleted(self):
        self.login(self.local)
        query={'q':'Quantas aferições tenho?'}
        self.assertIn('há 1 aferição',self.client.get(reverse('system_assistant'),query).json()['answer'])
        delete_measurement(self.ma,self.local,'Duplicação de teste')
        self.assertIn('há 0 aferição',self.client.get(reverse('system_assistant'),query).json()['answer'])
        data=self.client.get(reverse('system_assistant'),{'q':'Qual o contador de cobertura e revisões?'}).json()
        self.assertIn('é 2',data['answer'])

    def test_assistant_unknown_question_has_no_invented_answer_and_hides_admin_topics(self):
        self.login(self.local)
        data=self.client.get(reverse('system_assistant'),{'q':'zxyw-qwertyu765432'}).json()
        self.assertFalse(data['found']);self.assertEqual(data['sources'],[])
        data=self.client.get(reverse('system_assistant'),{'q':'permissões login usuário'}).json()
        self.assertNotIn('/administracao/',str(data))

    def test_all_knowledge_sources_resolve_and_use_internal_urls(self):
        from core.assistant import corpus, topic_url
        self.assertGreaterEqual(len(corpus()['documents']),30)
        for doc in corpus()['documents']:
            self.assertTrue(doc['id']);self.assertTrue(doc['text'])
            resolve(topic_url(doc).split('?')[0])
