import os
import time
from email import message_from_bytes, policy

from aiosmtpd.controller import Controller
from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from inbox.models import Attachment, Mailbox, Message


def safe_content(part) -> str:
    if part is None:
        return ""
    try:
        return part.get_content()
    except (LookupError, UnicodeDecodeError):
        return ""   # Неизвестная или битая кодировка


def clean_filename(raw) -> str:
    name = (raw or "attachment").replace("\\", "/")
    name = os.path.basename(name)
    name = "".join(ch for ch in name if ch.isprintable()).strip()
    return name[:200] or "attachment"


def extract_attachment(msg):
    result = []
    for part in msg.iter_attachments():
        if len(result) >= settings.MAX_ATTACHMENTS:
            break
        data = part.get_payload(decode=True)
        if not data or len(data) > settings.MAX_ATTACHMENTS_BYTES:
            continue    # пустые, вложенные письма и слишком большие файлы пропускаем

        result.append((clean_filename(part.get_filename()), part.get_content_type(), data))
    return result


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
        return "250 OK"

    async def handle_DATA(self, server, session, envelope):
        await sync_to_async(self.save)(envelope)
        return "250 Message accepted"

    def save(self, envelope):
        msg = message_from_bytes(envelope.content, policy=policy.default)
        text = safe_content(msg.get_body(preferencelist=("plain",)))
        html = safe_content(msg.get_body(preferencelist=("html",)))
        attachments = extract_attachment(msg)

        for rcpt in envelope.rcpt_tos:
            local = rcpt.split("@")[0]
            box = Mailbox.objects.filter(local_part=local).first()
            if not box:
                continue
            message = Message.objects.create(
                mailbox=box,
                sender=envelope.mail_from,
                subject=str(msg["subject"] or "")[:998],
                body=text[:100_000],
                html_body=html[:500_000],
            )
            for name, ctype, data in attachments:
                Attachment.objects.create(
                    message=message,
                    filename=name,
                    content_type=ctype[:255],
                    size=len(data),
                    file=ContentFile(data, name=name),
            )


class Command(BaseCommand):
    help = "Запускает учебный SMTP-сервер"

    def handle(self, *args, **options):
        controller = Controller(
            Handler(),
            hostname="127.0.0.1",
            port=settings.SMTP_PORT,
            data_size_limit=settings.MAX_MESSAGE_BYTES,
        )
        controller.start()
        self.stdout.write(f"SMTP слушает порт {settings.SMTP_PORT}")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            controller.stop()
    