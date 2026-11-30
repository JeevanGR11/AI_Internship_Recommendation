"""
InternAI - Phase 13 Transactional Email Service
Handles SMTP dispatching, HTML email templating, environment configuration,
and delivery auditing in EmailDeliveryLog.
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from models import db, User, EmailDeliveryLog

def utc_now():
    return datetime.now(timezone.utc)


class EmailService:
    def __init__(self):
        self.mail_server = os.environ.get('MAIL_SERVER', '').strip()
        try:
            self.mail_port = int(os.environ.get('MAIL_PORT', 587))
        except (ValueError, TypeError):
            self.mail_port = 587
        self.mail_username = os.environ.get('MAIL_USERNAME', '').strip()
        self.mail_password = os.environ.get('MAIL_PASSWORD', '').strip()
        self.mail_use_tls = os.environ.get('MAIL_USE_TLS', 'true').strip().lower() in ('true', '1', 'yes')
        self.mail_default_sender = os.environ.get('MAIL_DEFAULT_SENDER', 'InternAI Notifications <notifications@internai.local>').strip()
        self.app_url = os.environ.get('APP_BASE_URL', 'http://127.0.0.1:5000').strip()

    def is_configured(self) -> bool:
        """Checks if SMTP credentials are provided in the environment."""
        return bool(self.mail_server and self.mail_username and self.mail_password)

    def get_configuration_status(self) -> Dict[str, Any]:
        """Returns safe status dictionary of mail configuration without exposing secrets."""
        configured = self.is_configured()
        return {
            'configured': configured,
            'server': self.mail_server or 'None (Not configured)',
            'port': self.mail_port,
            'sender': self.mail_default_sender,
            'use_tls': self.mail_use_tls,
            'message': 'SMTP is configured for active email dispatch.' if configured else 'SMTP credentials not configured. In-app notifications will function normally.'
        }

    def send_email(
        self,
        user_id: Optional[int],
        recipient_email: str,
        subject: str,
        template_name: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Renders and dispatches a transactional HTML email.
        If SMTP is not configured, logs delivery failure honestly without breaking flow.
        """
        if not recipient_email or '@' not in recipient_email:
            return {'sent': False, 'error': 'Invalid recipient email address.'}

        html_body = self._render_template(template_name, context, subject)

        # Check configuration
        if not self.is_configured():
            # Log skipped delivery
            log = EmailDeliveryLog(
                user_id=user_id,
                email=recipient_email,
                subject=subject,
                template_name=template_name,
                status='Failed',
                error_message='SMTP not configured in environment (MAIL_SERVER/MAIL_USERNAME/MAIL_PASSWORD). Delivery skipped gracefully.'
            )
            db.session.add(log)
            db.session.commit()
            return {
                'sent': False,
                'status': 'Unconfigured',
                'log_id': log.id,
                'message': 'SMTP credentials not configured; in-app notification delivered.'
            }

        # Attempt SMTP Dispatch
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.mail_default_sender
            msg['To'] = recipient_email

            plain_text = context.get('message', subject)
            msg.attach(MIMEText(plain_text, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))

            with smtplib.SMTP(self.mail_server, self.mail_port, timeout=10) as server:
                if self.mail_use_tls:
                    server.starttls()
                server.login(self.mail_username, self.mail_password)
                server.sendmail(self.mail_default_sender, [recipient_email], msg.as_string())

            # Log Success
            log = EmailDeliveryLog(
                user_id=user_id,
                email=recipient_email,
                subject=subject,
                template_name=template_name,
                status='Sent',
                sent_at=utc_now()
            )
            db.session.add(log)
            db.session.commit()
            return {'sent': True, 'status': 'Sent', 'log_id': log.id}

        except Exception as e:
            error_msg = str(e)
            log = EmailDeliveryLog(
                user_id=user_id,
                email=recipient_email,
                subject=subject,
                template_name=template_name,
                status='Failed',
                error_message=f"SMTP Error: {error_msg}"
            )
            db.session.add(log)
            db.session.commit()
            return {'sent': False, 'status': 'Failed', 'error': error_msg, 'log_id': log.id}

    def _render_template(self, template_name: str, context: Dict[str, Any], subject: str) -> str:
        """
        Renders a responsive, royal-blue themed HTML email body.
        """
        student_name = context.get('student_name') or 'Student'
        title = context.get('title') or subject
        message = context.get('message') or ''
        action_url = context.get('action_url') or f"{self.app_url}/dashboard.html"
        action_text = context.get('action_text') or 'View in InternAI Dashboard'
        details = context.get('details') or {}

        # Details list items
        details_html = ""
        if details:
            details_rows = "".join(
                f"<tr><td style='padding:6px 12px;font-weight:600;color:#475569;width:35%;border-bottom:1px solid #f1f5f9;'>{k}</td>"
                f"<td style='padding:6px 12px;color:#0f172a;border-bottom:1px solid #f1f5f9;'>{v}</td></tr>"
                for k, v in details.items()
            )
            details_html = f"""
            <div style="margin:20px 0;background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;overflow:hidden;">
              <table style="width:100%;border-collapse:collapse;font-size:14px;">
                {details_rows}
              </table>
            </div>
            """

        return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{subject}</title>
</head>
<body style="font-family:'Segoe UI',Roboto,-apple-system,sans-serif;margin:0;padding:24px;background-color:#f4f7fc;color:#0f172a;">
  <table role="presentation" style="max-width:600px;margin:0 auto;background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 20px rgba(15,23,42,0.06);border:1px solid #e2e8f0;">
    <!-- Header -->
    <tr>
      <td style="background:linear-gradient(135deg, #1e3a8a 0%, #1d4ed8 100%);padding:28px 32px;color:#ffffff;">
        <table style="width:100%;">
          <tr>
            <td>
              <div style="font-size:22px;font-weight:800;letter-spacing:-0.5px;">Intern<span style="color:#60a5fa;">AI</span></div>
              <div style="font-size:12px;opacity:0.85;margin-top:2px;">AI-Based Internship Recommendation & Skill Gap Analysis</div>
            </td>
            <td style="text-align:right;">
              <span style="background:rgba(255,255,255,0.18);padding:4px 10px;border-radius:9999px;font-size:11px;font-weight:700;letter-spacing:0.5px;text-transform:uppercase;">Notification</span>
            </td>
          </tr>
        </table>
      </td>
    </tr>

    <!-- Body -->
    <tr>
      <td style="padding:32px;">
        <h2 style="margin:0 0 8px 0;font-size:20px;font-weight:700;color:#0f172a;">{title}</h2>
        <p style="margin:0 0 16px 0;font-size:15px;color:#475569;">Hello <strong>{student_name}</strong>,</p>
        
        <p style="margin:0 0 20px 0;font-size:15px;line-height:1.6;color:#334155;">
          {message}
        </p>

        {details_html}

        <!-- Action Button -->
        <div style="margin:28px 0 24px 0;text-align:center;">
          <a href="{action_url}" style="background-color:#1d4ed8;color:#ffffff;text-decoration:none;padding:12px 28px;border-radius:8px;font-weight:600;font-size:14px;display:inline-block;box-shadow:0 4px 12px rgba(29,78,216,0.25);">
            {action_text} &rarr;
          </a>
        </div>

        <p style="margin:24px 0 0 0;font-size:12px;color:#94a3b8;border-top:1px solid #f1f5f9;padding-top:16px;">
          You received this message because notifications are enabled in your InternAI account settings. You can manage your preferences on your dashboard.
        </p>
      </td>
    </tr>

    <!-- Footer -->
    <tr>
      <td style="background:#f8fafc;padding:16px 32px;text-align:center;font-size:12px;color:#64748b;border-top:1px solid #e2e8f0;">
        &copy; {datetime.now().year} InternAI System. Machine Learning & Career Intelligence Platform.
      </td>
    </tr>
  </table>
</body>
</html>"""
