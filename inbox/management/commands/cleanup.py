from django.core.management.base import BaseCommand
from django.utils import timezone
from inbox.models import Mailbox


class Command(BaseCommand):
    help = "Удаляет просроченные ящики"

    def handle(self, *args, **options):
        count, _ = Mailbox.objects.filter(expires_at__lt=timezone.now()).delete()
        self.stdout.write(f"Удалено объектов: {count}")