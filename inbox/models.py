from django.conf import settings
from django.utils import timezone
from django.db import models
import secrets
from datetime import timedelta


def generate_local_part() -> str:
    # 10 случайных символов, криптографически стойких
    return secrets.token_hex(5)


def default_expiry():
    return timezone.now() + timedelta(minutes=settings.MAILBOX_LIFETIME_MINUTES)


class Mailbox(models.Model):
    local_part = models.CharField(max_length=32, unique=True, default=generate_local_part)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(default=default_expiry)

    @property
    def address(self) -> str:
        return f"{self.local_part}@{settings.MAIL_DOMAIN}"

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    def extend(self, minutes: int = 10):
        self.expires_at = timezone.now() + timedelta(minutes=minutes)
        self.save(update_fields=["expires_at"])

    def __str__(self):
        return self.address


class Message(models.Model):
    mailbox = models.ForeignKey(Mailbox, on_delete=models.CASCADE, related_name="messages")
    sender = models.CharField(max_length=320)
    subject = models.CharField(max_length=998, blank=True)
    body = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        return f"{self.sender}: {self.subject}"