import smtplib
import requests
from email.message import EmailMessage
from .config import settings
import asyncio

async def send_email_alert(subject, body, to_addrs):
    if not settings.SMTP_HOST or not to_addrs:
        return False
    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = settings.SMTP_FROM or 'no-reply@example.com'
    msg['To'] = ','.join(to_addrs if isinstance(to_addrs, (list,tuple)) else [to_addrs])
    msg.set_content(body)
    try:
        s = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10)
        if settings.SMTP_STARTTLS:
            s.starttls()
        if settings.SMTP_USER:
            s.login(settings.SMTP_USER, settings.SMTP_PASS)
        s.send_message(msg)
        s.quit()
        return True
    except Exception as e:
        print('email alert failed', e)
        return False

async def send_slack_alert(text):
    if not settings.SLACK_WEBHOOK:
        return False
    try:
        requests.post(settings.SLACK_WEBHOOK, json={'text': text}, timeout=5)
        return True
    except Exception as e:
        print('slack alert failed', e)
        return False

async def send_sms_alert(body, to_number):
    if not settings.TWILIO_SID or not settings.TWILIO_TOKEN or not to_number:
        return False
    try:
        from twilio.rest import Client
        client = Client(settings.TWILIO_SID, settings.TWILIO_TOKEN)
        client.messages.create(body=body, from_=settings.TWILIO_FROM, to=to_number)
        return True
    except Exception as e:
        print('sms alert failed', e)
        return False

async def dispatch_alerts(subject, body):
    tasks = []
    if settings.ALERT_EMAILS:
        recipients = [e.strip() for e in settings.ALERT_EMAILS.split(',') if e.strip()]
        tasks.append(send_email_alert(subject, body, recipients))
    if settings.SLACK_WEBHOOK:
        tasks.append(send_slack_alert(f"{subject}\\n\\n{body}"))
    if settings.ALERT_PHONE_NUMBERS:
        nums = [n.strip() for n in settings.ALERT_PHONE_NUMBERS.split(',') if n.strip()]
        for n in nums:
            tasks.append(send_sms_alert(body, n))
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    return True
