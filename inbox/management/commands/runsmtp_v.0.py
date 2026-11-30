import time

from aiosmtpd.controller import Controller
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from email import message_from_bytes, policy
from asgiref.sync import sync_to_async
from inbox.models import Mailbox, Message


class Handler:
    async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
        local, _, domain = address.partition("@")
        if domain.lower() != settings.MAIL_DOMAIN:
            return "550 Relay denied"
        exists = await sync_to_async(
            Mailbox.objects.filter(local_part=local, expires_at__gt=timezone.now()).exists)()
        if not exists:
            return "550 No such user"
        envelope.rcpt_tos.append(address)
        return "250 ok"

    async def handle_DATA(self, server, session, envelope):
        await sync_to_async(self.save)(envelope)
        return "250 Message accepted"

    def save(self, envelope):
        msg = message_from_bytes(envelope.content, policy=policy.default)
        body_part = msg.get_body(preferencelist=("plain", "html"))
        body = body_part.get_content() if body_part else ""
        for rcpt in envelope.rcpt_tos:
            local = rcpt.split("@")[0]
            box = Mailbox.objects.filter(local_part=local).first()
            if box:
                Message.objects.create(
                    mailbox=box,
                    sender=envelope.mail_from,
                    subject=str(msg["subject"] or "")[:998],
                    body=body[:100_000],
                )


class Command(BaseCommand):
    help = "Запускает учебный SMTP-сервер"

    def handle(self, *args, **options):
        controller = Controller(Handler(), hostname="0.0.0.0", port=settings.SMTP_PORT)
        controller.start()
        self.stdout.write(f"SMTP слушает порт {settings.SMTP_PORT}")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            controller.stop()