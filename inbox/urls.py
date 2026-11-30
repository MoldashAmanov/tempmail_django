from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("create/", views.create_mailbox, name="create"),
    path("box/<str:local_part>/", views.mailbox_view, name="mailbox"),
    path("box/<str:local_part>/extend/", views.extend_mailbox, name="extend"),
    path("message/<int:pk>/delete/", views.delete_message, name="delete_message"),
    path("message/<int:pk>/html/", views.message_html, name="message-html"),
    path("attachment/<int:pk>/", views.download_attachement, name="download_attachment"),
]