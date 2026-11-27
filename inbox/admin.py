from django.contrib import admin
from .models import Mailbox, Message

@admin.register(Mailbox)
class MailboxAdmin(admin.ModelAdmin):
    list_display = ("local_part", "created_at", "expires_at")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("sender", "subject", "mailbox", "received_at")