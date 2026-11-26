from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from .models import Mailbox, Message


def home(request):
    return render(request, "inbox/home.html")


@require_POST
def create_mailbox(request):
    mailbox = Mailbox.objects.create()
    request.session["mailbox_id"] = mailbox.pk
    return redirect("mailbox", local_part=mailbox.local_part)


def mailbox_view(request, local_part):
    mailbox = get_object_or_404(Mailbox, local_part=local_part)
    # Доступ только владельце ящика (по сессии)
    if request.session.get("mailbox_id") != mailbox.pk:
        return redirect("home")
    if mailbox.is_expired:
        mailbox.delete()
        return redirect("home")
    return render(request, "inbox/mailbox.html", {
        "mailbox": mailbox,
        "messages_list": mailbox.messages.all(),
    })


@require_POST
def extend_mailbox(request, local_part):
    mailbox = get_object_or_404(Mailbox, local_part=local_part, pk=request.session.get(["mailbox_id"]))
    mailbox.extend()
    return redirect("mailbox",local_part=local_part)


@require_POST
def delete_message(request, pk):
    message = get_object_or_404(Message, pk=pk, mailbox_id=request.session.get(["mailbox_id"]))
    local_part = message.mailbox.local_part
    message.delete()
    return redirect ("mailbox", local_part=local_part)
