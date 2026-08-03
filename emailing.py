import os
import smtplib
from pathlib import Path
from email.message import EmailMessage

import filetype


SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

SENDER = "rajendraseku@gmail.com"
RECEIVER = "rajseku@outlook.com"
PASSWORD = "aiel nynw vrbq gemo"


def send_email(image_path: str | Path) -> None:
    """Send an email with an image attachment."""

    path = Path(image_path)

    if not path.is_file():
        raise FileNotFoundError(f"Image file not found: {path}")

    image_data = path.read_bytes()

    kind = filetype.guess(image_data)

    if kind is None or not kind.mime.startswith("image/"):
        raise ValueError(f"Unsupported or unrecognized image file: {path}")

    maintype, subtype = kind.mime.split("/", maxsplit=1)

    email_message = EmailMessage()
    email_message["Subject"] = "New customer showed up!"
    email_message["From"] = SENDER
    email_message["To"] = RECEIVER
    email_message.set_content("Hey, we just saw a new customer!")

    email_message.add_attachment(
        image_data,
        maintype=maintype,
        subtype=subtype,
        filename=path.name,
    )

    with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as gmail:
        gmail.ehlo()
        gmail.starttls()
        gmail.ehlo()
        gmail.login(SENDER, PASSWORD)
        gmail.send_message(email_message)


if __name__ == "__main__":
    if not all((SENDER, RECEIVER, PASSWORD)):
        raise RuntimeError(
            "Set EMAIL_SENDER, EMAIL_RECEIVER, and "
            "EMAIL_APP_PASSWORD environment variables."
        )

    send_email("images/40.png")