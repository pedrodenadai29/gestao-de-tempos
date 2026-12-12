from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Identifica a instância e o perfil para o inicializador.'

    def handle(self, *args, **options):
        self.stdout.write(settings.APP_SIGNATURE)
