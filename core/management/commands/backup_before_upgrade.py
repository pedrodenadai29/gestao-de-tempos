import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone


class Command(BaseCommand):
    help = 'Preserva uma cópia SQLite quando há migrações pendentes.'

    def handle(self, *args, **options):
        if connection.vendor != 'sqlite':
            return
        source = Path(connection.settings_dict['NAME'])
        if not source.is_file() or not source.stat().st_size:
            return
        executor = MigrationExecutor(connection)
        if not executor.migration_plan(executor.loader.graph.leaf_nodes()):
            return
        folder = settings.BASE_DIR / 'backups' / settings.APP_PROFILE.lower()
        folder.mkdir(parents=True, exist_ok=True)
        destination = folder / f'antes-atualizacao-{timezone.now():%Y%m%d-%H%M%S-%f}.sqlite3'
        with sqlite3.connect(source) as original, sqlite3.connect(destination) as backup:
            original.backup(backup)
        self.stdout.write(f'Backup anterior à migração criado em backups/{settings.APP_PROFILE.lower()}/{destination.name}.')
