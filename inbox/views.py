from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST, require_GET
from django.http import FileResponse, Http404, HttpResponse
from .models import Mailbox, Message, Attachment
from .ratelimit import rate_limit


def home(request):
    return render(request, "inbox/home.html")


@require_POST
@rate_limit("create", "RATE_LIMIT_CREATE")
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
        "messages_list": mailbox.messages.prefetch_related("attachments"),
    })


@require_POST
def extend_mailbox(request, local_part):
    mailbox = get_object_or_404(Mailbox, local_part=local_part, pk=request.session.get("mailbox_id"))
    mailbox.extend()
    return redirect("mailbox",local_part=local_part)


@require_POST
def delete_message(request, pk):
    message = get_object_or_404(Message, pk=pk, mailbox_id=request.session.get("mailbox_id"))
    local_part = message.mailbox.local_part
    message.delete()
    return redirect ("mailbox", local_part=local_part)


def _own_message_or_404(request, pk):
    message = get_object_or_404(
        Message.objects.select_related("mailbox"),
        pk=pk,
        mailbox_id=request.session.get("mailbox_id"),
    )
    if message.mailbox.is_expired:
        raise Http404
    return message


@require_GET
def message_html(request, pk):
    """HTML-письмо отдельным документом с жесткой политикой безопасности"""
    message = _own_message_or_404(request, pk)
    allow_images = request.GET.get("images") == "1"
    img_src = "data: https:" if allow_images else "data:"

    csp = (
        "default-src ;none'; "
        f"img-src {img_src}; "
        "style-scr 'unsafe-inline'; "
        "base-uri 'self'; "
        "form-action 'none'; "
        "sandbox allow-popups allow-popups-to-escape-sandbox"
    )
    document = (
        "<meta charset='utf-8'><base target='_blank'>" + message.html_body
    )
    response = HttpResponse(document, content_type="text/html; charset=utf-8")
    response["Content-Security-Policy"] = csp
    response["X-Content-Type-Options"] = "nosniff"
    response["Referrer-Policy"] = "no-referrer"
    response["Cache-Control"] = "no-store"
    return response


@require_GET
def download_attachement(request, pk):
    attachment = get_object_or_404(
        Attachment.objects.select_related("message__mailbox"),
        pk=pk,
        message__mailbox_id=request.session.get("mailbox_id"),
    )
    if attachment.message.mailbox.is_expired:
        raise Http404
    response = FileResponse(
        attachment.file.open("rb"),
        as_attachment=True,
        filename=attachment.filename,
        content_type="application/octet-stream",
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response