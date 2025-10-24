"""Email service for sending verification and notification emails."""
import logging
from pathlib import Path

from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from jinja2 import Environment, FileSystemLoader
from pydantic import EmailStr

from app.core.config import settings

logger = logging.getLogger(__name__)

# Email configuration
conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=settings.USE_CREDENTIALS,
    VALIDATE_CERTS=settings.VALIDATE_CERTS,
)

fast_mail = FastMail(conf)

# Setup Jinja2 template environment
template_dir = Path(__file__).parent.parent / "templates" / "email"
template_env = Environment(loader=FileSystemLoader(str(template_dir)))


async def send_verification_email(email: EmailStr, token: str, username: str = None):
    """
    Send email verification link to user.

    Args:
        email: User's email address
        token: Verification token
        username: User's name (optional)
    """
    try:
        verification_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"

        # Render HTML template
        template = template_env.get_template("verification.html")
        html_content = template.render(
            username=username or email,
            verification_url=verification_url,
            app_name=settings.APP_NAME,
        )

        message = MessageSchema(
            subject=f"Verify your email for {settings.APP_NAME}",
            recipients=[email],
            body=html_content,
            subtype=MessageType.html,
        )

        await fast_mail.send_message(message)
        logger.info(f"Verification email sent to {email}")

    except Exception as e:
        logger.error(f"Failed to send verification email to {email}: {str(e)}")
        raise


async def send_password_reset_email(email: EmailStr, token: str, username: str = None):
    """
    Send password reset link to user.

    Args:
        email: User's email address
        token: Password reset token
        username: User's name (optional)
    """
    try:
        reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"

        # Render HTML template
        template = template_env.get_template("password_reset.html")
        html_content = template.render(
            username=username or email,
            reset_url=reset_url,
            app_name=settings.APP_NAME,
        )

        message = MessageSchema(
            subject=f"Password Reset Request - {settings.APP_NAME}",
            recipients=[email],
            body=html_content,
            subtype=MessageType.html,
        )

        await fast_mail.send_message(message)
        logger.info(f"Password reset email sent to {email}")

    except Exception as e:
        logger.error(f"Failed to send password reset email to {email}: {str(e)}")
        raise


async def send_welcome_email(email: EmailStr, username: str = None):
    """
    Send welcome email to newly registered user.

    Args:
        email: User's email address
        username: User's name (optional)
    """
    try:
        # Render HTML template
        template = template_env.get_template("welcome.html")
        html_content = template.render(
            username=username or email,
            app_name=settings.APP_NAME,
            login_url=f"{settings.FRONTEND_URL}/login",
        )

        message = MessageSchema(
            subject=f"Welcome to {settings.APP_NAME}!",
            recipients=[email],
            body=html_content,
            subtype=MessageType.html,
        )

        await fast_mail.send_message(message)
        logger.info(f"Welcome email sent to {email}")

    except Exception as e:
        logger.error(f"Failed to send welcome email to {email}: {str(e)}")
        # Don't raise - welcome email is not critical
