import smtplib
from email.message import EmailMessage

m = EmailMessage()
m["From"] = "test@example.com"
m["To"] = "YOUR_MAIL@tempmail.local"
m["Subject"] = "Hallo"
m.set_content("sending test message...")
with smtplib.SMTP("localhost", 8025) as s:
    s.send_message(m)