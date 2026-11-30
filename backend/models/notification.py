"""
InternAI - Phase 13 Smart Notifications and Email Models
Provides database models for:
1. In-App Notifications (Notification)
2. Deduplication Event Ledger (NotificationEvent)
3. Platform Administrator Announcements (Announcement)
4. Email Delivery Audit Trail (EmailDeliveryLog)
5. User Notification Preferences (NotificationPreference)
"""

from datetime import datetime, timezone
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

VALID_NOTIFICATION_TYPES = [
    'recommendation',
    'application_created',
    'application_status',
    'interview_reminder',
    'deadline_reminder',
    'roadmap_reminder',
    'module_completed',
    'roadmap_completed',
    'announcement'
]


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), nullable=False, index=True)
    related_record_id = db.Column(db.Integer, nullable=True)
    related_type = db.Column(db.String(50), nullable=True)  # internship, application, roadmap, module, announcement
    action_url = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)

    # Relationships
    user = db.relationship('User', backref=db.backref('notifications', cascade='all, delete-orphan', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'message': self.message,
            'notification_type': self.notification_type,
            'related_record_id': self.related_record_id,
            'related_type': self.related_type,
            'action_url': self.action_url or self._default_action_url(),
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def _default_action_url(self):
        if self.notification_type in ('application_created', 'application_status', 'interview_reminder'):
            return 'applications.html'
        elif self.notification_type in ('deadline_reminder', 'recommendation'):
            return 'recommendations.html'
        elif self.notification_type in ('roadmap_reminder', 'module_completed', 'roadmap_completed'):
            return 'roadmap.html'
        elif self.notification_type == 'announcement':
            return 'notifications.html'
        return 'dashboard.html'

    def __repr__(self):
        return f"<Notification #{self.id} User:{self.user_id} Type:{self.notification_type} Read:{self.is_read}>"


class NotificationEvent(db.Model):
    """
    Deduplication event log to guarantee idempotency across scheduler runs.
    Ensures interview and deadline reminder alerts are not triggered repeatedly.
    """
    __tablename__ = 'notification_events'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    event_key = db.Column(db.String(180), nullable=False, unique=True, index=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def __repr__(self):
        return f"<NotificationEvent #{self.id} Key:{self.event_key}>"


class Announcement(db.Model):
    """
    Platform-wide broadcast announcements created by system administrators.
    """
    __tablename__ = 'announcements'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    priority = db.Column(db.String(20), default='Normal', nullable=False)  # Normal, High, Urgent
    target_role = db.Column(db.String(20), default='student', nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    author = db.relationship('User', foreign_keys=[admin_id], backref=db.backref('authored_announcements', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'admin_id': self.admin_id,
            'author_name': self.author.full_name if self.author else 'System Administrator',
            'title': self.title,
            'content': self.content,
            'priority': self.priority,
            'target_role': self.target_role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<Announcement #{self.id} '{self.title}' Priority:{self.priority} Active:{self.is_active}>"


class EmailDeliveryLog(db.Model):
    """
    Audit log of dispatched and attempted transactional and reminder emails.
    """
    __tablename__ = 'email_delivery_logs'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, index=True)
    email = db.Column(db.String(150), nullable=False, index=True)
    subject = db.Column(db.String(255), nullable=False)
    template_name = db.Column(db.String(80), nullable=True)
    status = db.Column(db.String(20), default='Pending', nullable=False, index=True)  # Pending, Sent, Failed
    error_message = db.Column(db.Text, nullable=True)
    sent_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)

    # Relationships
    recipient = db.relationship('User', foreign_keys=[user_id], backref=db.backref('email_logs', lazy='dynamic'))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'email': self.email,
            'subject': self.subject,
            'template_name': self.template_name,
            'status': self.status,
            'error_message': self.error_message,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<EmailDeliveryLog #{self.id} To:{self.email} Status:{self.status}>"


class NotificationPreference(db.Model):
    """
    Student user preferences for in-app alerts and transactional email channels.
    """
    __tablename__ = 'notification_preferences'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    in_app_enabled = db.Column(db.Boolean, default=True, nullable=False)
    email_enabled = db.Column(db.Boolean, default=True, nullable=False)
    interview_reminders = db.Column(db.Boolean, default=True, nullable=False)
    deadline_reminders = db.Column(db.Boolean, default=True, nullable=False)
    learning_reminders = db.Column(db.Boolean, default=True, nullable=False)
    recommendation_alerts = db.Column(db.Boolean, default=True, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    user = db.relationship('User', backref=db.backref('notification_preference', uselist=False, cascade='all, delete-orphan'))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'in_app_enabled': self.in_app_enabled,
            'email_enabled': self.email_enabled,
            'interview_reminders': self.interview_reminders,
            'deadline_reminders': self.deadline_reminders,
            'learning_reminders': self.learning_reminders,
            'recommendation_alerts': self.recommendation_alerts,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<NotificationPreference User:{self.user_id} InApp:{self.in_app_enabled} Email:{self.email_enabled}>"
