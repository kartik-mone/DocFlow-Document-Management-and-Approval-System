import smtplib # Python's built-in library for sending email over SMTP
from email.message import EmailMessage  # Used to build the email (From, To, Subject, body)
from app.config import settings  # SMTP values read from .env

# Called in the background by submit() and decide() in document_service.py
def send_email(to: str, subject: str, body: str):
    # No mail server configured: just print the email in the terminal
    if not settings.SMTP_HOST:   # development mode
        print(f"\n--- EMAIL to {to} ---\n{subject}\n{body}\n")
        return


    # Create the email
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = settings.SMTP_USER, to, subject
    msg.set_content(body)


    # Connect to the mail server (give up after 15 seconds).
    # "with" closes the connection automatically
    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as smtp:
        smtp.starttls()  # Encrypt the connection before sending the password
        smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)  # Log in with your email and app password
        smtp.send_message(msg)  # Send the email