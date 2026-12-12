import os
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import Factory, Organization, UserFactoryAccess


def save_initial_access(username, password):
    """Created on the user's first run; no password is shipped in source."""
    path = settings.BASE_DIR / f'acessos-iniciais-{settings.APP_PROFILE.lower()}.txt'
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(descriptor, 'a', encoding='utf-8') as handle:
        handle.write(f'Gestão de Tempos — {settings.APP_PROFILE}\nLogin: {username}\nSenha inicial: {password}\n'
                     'Altere a senha em Administração > Acessos.\n\n')
    return path.name


class Command(BaseCommand):
    help = 'Prepara acessos por fábrica sem misturar as bases REAL e TESTE.'

    def add_arguments(self, parser):
        parser.add_argument('--seed-demo', action='store_true')
        parser.add_argument('--materials', type=int, default=50)
        parser.add_argument('--measurements-per-item', type=int, default=10)

    def handle(self, *args, **options):
        if options['seed_demo'] and settings.APP_PROFILE != 'TEST':
            raise CommandError('Dados de demonstração não podem ser gerados no ambiente REAL.')
        self._prepare_access()
        if options['seed_demo']:
            call_command('seed_demo_data', materials=options['materials'],
                         measurements_per_item=options['measurements_per_item'], user='demo-admin',
                         stdout=self.stdout, stderr=self.stderr)
        self.stdout.write(self.style.SUCCESS(f'Ambiente {settings.APP_PROFILE} e perfis de acesso preparados.'))

    @transaction.atomic
    def _prepare_access(self):
        organization, _ = Organization.objects.get_or_create(code='EMPRESA', defaults={'name': 'Empresa', 'active': True})
        factory = Factory.objects.filter(organization=organization, code__iexact='DEMO-01').first()
        if factory is None and settings.APP_PROFILE == 'TEST':
            factory = Factory.objects.filter(organization=organization, code='DEMO-01').first()
            if factory:
                factory.code = 'DEMO-01'
                factory.name = 'Unidade de demonstração 01'
                factory.save(update_fields=['code', 'name', 'updated_at'])
        if factory is None:
            factory = Factory.objects.create(organization=organization, code='DEMO-01', name='Unidade de demonstração 01')
        User = get_user_model()
        primary = User.objects.filter(username__iexact='demo-admin').first()
        legacy = User.objects.filter(username__iexact='admin').first()
        if primary is None and legacy:
            primary = legacy
            primary.username = 'demo-admin'
            primary.save(update_fields=['username'])
            self.stdout.write('Login admin alterado para demo-admin; senha e histórico preservados.')
        if primary is None:
            password = os.getenv('GESTAO_TEMPOS_ADMIN_PASSWORD') or secrets.token_urlsafe(14)
            primary = User.objects.create_user('demo-admin', password=password, is_staff=True, is_superuser=True)
            filename = save_initial_access(primary.username, password)
            self.stdout.write(f'Acesso demo-admin criado. Consulte {filename}.')
        if legacy and primary.pk != legacy.pk and legacy.is_active:
            legacy.is_active = False
            legacy.save(update_fields=['is_active'])
        UserFactoryAccess.objects.get_or_create(user=primary, defaults={'can_view_all': True, 'can_edit_all': True, 'can_validate': True})
        secondary = User.objects.filter(username__iexact='demo-user').first()
        if secondary is None:
            password = secrets.token_urlsafe(14)
            secondary = User.objects.create_user('demo-user', password=password)
            filename = save_initial_access(secondary.username, password)
            self.stdout.write(f'Acesso demo-user criado. Consulte {filename}.')
        UserFactoryAccess.objects.get_or_create(user=secondary, defaults={
            'factory': factory, 'can_view_all': False, 'can_edit_all': False, 'can_validate': True,
        })
        if secondary.is_superuser or secondary.is_staff:
            secondary.is_superuser = False
            secondary.is_staff = False
            secondary.save(update_fields=['is_superuser', 'is_staff'])
        for user in User.objects.exclude(pk__in=[primary.pk, secondary.pk]):
            UserFactoryAccess.objects.get_or_create(user=user, defaults={
                'can_view_all': user.is_superuser, 'can_edit_all': user.is_superuser,
                'can_validate': user.is_superuser,
            })
