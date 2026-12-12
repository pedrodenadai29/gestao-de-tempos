from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from core.importer import create_import_preview, execute_import
from core.access import require_global_editor


class Command(BaseCommand):
    help = 'Importa uma planilha XLSX/CSV de roteiros pelo mesmo pipeline auditável da interface web.'

    def add_arguments(self, parser):
        parser.add_argument('path', type=str)
        parser.add_argument('--user', default='pcicilini')

    def handle(self, *args, **options):
        path = Path(options['path']).resolve()
        if not path.exists():
            raise CommandError(f'Arquivo não encontrado: {path}')
        User = get_user_model()
        try:
            user = User.objects.get(username=options['user'])
        except User.DoesNotExist as exc:
            raise CommandError(f'Usuário {options["user"]!r} não encontrado. Execute bootstrap_system primeiro.') from exc
        require_global_editor(user)

        with path.open('rb') as handle:
            wrapped = File(handle, name=path.name)
            batch = create_import_preview(wrapped, user)
        self.stdout.write(f'Validação: {batch.total_rows} linhas, {batch.valid_rows} válidas, {batch.error_rows} com erro.')
        if batch.status == 'COMPLETED':
            self.stdout.write(self.style.SUCCESS(
                f'Arquivo já processado. {batch.operations_ignored} operações foram ignoradas sem releitura integral.'
            ))
            return
        if batch.error_rows:
            raise CommandError(f'Importação bloqueada. Consulte o lote #{batch.pk} pela interface para ver as inconsistências.')
        execute_import(batch)
        self.stdout.write(self.style.SUCCESS(
            f'Importação #{batch.pk} concluída: {batch.routes_created} roteiros novos, '
            f'{batch.operations_created} operações novas e {batch.operations_ignored} inalteradas ignoradas.'
        ))
