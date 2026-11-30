import smtplib
from email.message import EmailMessage

m = EmailMessage()
m["From"] = "test@example.com"
m["To"] = "2db6138a3d@tempmail.local"
m["Subject"] = "Hallo"
m.set_content("sending test message...")
m.add_alternative(
    "<h1>Заголовок</h1><script>alert('xss')</script>"
    "<a href='https://example.com'>ссылка</a>"
    "<img src='https://example.com/pixel.png'>",
    subtype="html",
)
m.add_attachment(b"hello", maintype="text", subtype="plain", filename="note.txt")
with smtplib.SMTP("localhost", 8025) as s:
    s.send_message(m)