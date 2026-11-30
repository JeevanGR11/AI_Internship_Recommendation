"""
InternAI - Phase 13 Smart Notification Service
Manages student notification lifecycle, unread counters, in-app alerts,
transactional email triggers, deduplication ledger, and scheduled reminders.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from sqlalchemy import or_, and_

from models import (
    db, User, Internship, InternshipApplication,
    LearningRoadmap, RoadmapModule, Recommendation,
    Notification, NotificationEvent, Announcement,
    NotificationPreference, VALID_NOTIFICATION_TYPES
)
from .email_service import EmailService

def utc_now():
    return datetime.now(timezone.utc)


class NotificationService:
    def __init__(self):
        self.email_service = EmailService()

    # =========================================================================
    # 1. User Preferences
    # =========================================================================
    def get_or_create_preferences(self, user_id: int) -> NotificationPreference:
        """Retrieves or initializes the student's notification settings."""
        pref = NotificationPreference.query.filter_by(user_id=user_id).first()
        if not pref:
            pref = NotificationPreference(
                user_id=user_id,
                in_app_enabled=True,
                email_enabled=True,
                interview_reminders=True,
                deadline_reminders=True,
                learning_reminders=True,
                recommendation_alerts=True
            )
            db.session.add(pref)
            db.session.commit()
        return pref

    def update_preferences(self, user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """Updates user alert preferences."""
        pref = self.get_or_create_preferences(user_id)

        for field in [
            'in_app_enabled', 'email_enabled', 'interview_reminders',
            'deadline_reminders', 'learning_reminders', 'recommendation_alerts'
        ]:
            if field in data:
                setattr(pref, field, bool(data[field]))

        pref.updated_at = utc_now()
        db.session.commit()
        return pref.to_dict()

    # =========================================================================
    # 2. Notification Dispatch & Creation
    # =========================================================================
    def create_notification(
        self,
        user_id: int,
        title: str,
        message: str,
        notification_type: str,
        related_record_id: Optional[int] = None,
        related_type: Optional[str] = None,
        action_url: Optional[str] = None,
        email_subject: Optional[str] = None,
        email_context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Creates an in-app notification and optionally dispatches an email
        if enabled by student preferences.
        """
        user = db.session.get(User, user_id)
        if not user or not user.is_active:
            return None

        pref = self.get_or_create_preferences(user_id)

        # Type-specific preference toggle evaluation
        type_allowed = True
        if notification_type == 'interview_reminder' and not pref.interview_reminders:
            type_allowed = False
        elif notification_type == 'deadline_reminder' and not pref.deadline_reminders:
            type_allowed = False
        elif notification_type in ('roadmap_reminder', 'module_completed', 'roadmap_completed') and not pref.learning_reminders:
            type_allowed = False
        elif notification_type == 'recommendation' and not pref.recommendation_alerts:
            type_allowed = False

        created_notification = None

        # 1. In-App Notification Record
        if pref.in_app_enabled and type_allowed:
            notif = Notification(
                user_id=user_id,
                title=title,
                message=message,
                notification_type=notification_type,
                related_record_id=related_record_id,
                related_type=related_type,
                action_url=action_url,
                is_read=False,
                created_at=utc_now()
            )
            db.session.add(notif)
            db.session.commit()
            created_notification = notif.to_dict()

        # 2. Email Notification Dispatch
        if pref.email_enabled and type_allowed and user.email:
            subject = email_subject or f"[InternAI] {title}"
            ctx = email_context or {}
            ctx.setdefault('student_name', user.full_name or 'Student')
            ctx.setdefault('title', title)
            ctx.setdefault('message', message)
            if action_url:
                ctx.setdefault('action_url', f"{self.email_service.app_url}/{action_url}")

            self.email_service.send_email(
                user_id=user_id,
                recipient_email=user.email,
                subject=subject,
                template_name=notification_type,
                context=ctx
            )

        return created_notification

    # =========================================================================
    # 3. Notification Queries, Unread Counter, Read & Delete
    # =========================================================================
    def get_student_notifications(
        self,
        user_id: int,
        filter_type: str = 'all',
        unread_only: bool = False,
        page: int = 1,
        per_page: int = 15
    ) -> Dict[str, Any]:
        """Fetches paginated notifications for the student."""
        query = Notification.query.filter_by(user_id=user_id)

        if unread_only:
            query = query.filter_by(is_read=False)

        if filter_type and filter_type != 'all':
            if filter_type == 'applications':
                query = query.filter(Notification.notification_type.in_(['application_created', 'application_status']))
            elif filter_type == 'interviews':
                query = query.filter(Notification.notification_type == 'interview_reminder')
            elif filter_type == 'deadlines':
                query = query.filter(Notification.notification_type == 'deadline_reminder')
            elif filter_type == 'roadmap':
                query = query.filter(Notification.notification_type.in_(['roadmap_reminder', 'module_completed', 'roadmap_completed']))
            elif filter_type == 'announcements':
                query = query.filter(Notification.notification_type == 'announcement')
            else:
                query = query.filter(Notification.notification_type == filter_type)

        query = query.order_by(Notification.created_at.desc())
        total = query.count()
        unread_count = self.get_unread_count(user_id)

        notifications = query.offset((page - 1) * per_page).limit(per_page).all()

        return {
            'total': total,
            'unread_count': unread_count,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if per_page else 1,
            'notifications': [n.to_dict() for n in notifications]
        }

    def get_unread_count(self, user_id: int) -> int:
        """Returns the number of unread notifications."""
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()

    def mark_as_read(self, user_id: int, notification_id: int) -> Dict[str, Any]:
        """Marks a single notification as read with ownership protection."""
        notif = db.session.get(Notification, notification_id)
        if not notif or notif.user_id != user_id:
            raise ValueError(f"Notification #{notification_id} not found or access denied.")

        notif.is_read = True
        db.session.commit()
        return notif.to_dict()

    def mark_all_as_read(self, user_id: int) -> int:
        """Marks all unread notifications for student as read."""
        updated = Notification.query.filter_by(user_id=user_id, is_read=False).update(
            {'is_read': True},
            synchronize_session='fetch'
        )
        db.session.commit()
        return updated

    def delete_notification(self, user_id: int, notification_id: int) -> bool:
        """Deletes a notification, enforcing student ownership."""
        notif = db.session.get(Notification, notification_id)
        if not notif or notif.user_id != user_id:
            raise ValueError(f"Notification #{notification_id} not found or access denied.")

        db.session.delete(notif)
        db.session.commit()
        return True

    # =========================================================================
    # 4. Phase 12 Application Status Change Triggers
    # =========================================================================
    def notify_application_created(self, user_id: int, application: InternshipApplication):
        """Dispatches notification when a student tracks or saves an internship."""
        intern = application.internship
        company = intern.company if intern else "Company"
        title = intern.title if intern else "Internship Role"
        status = application.status

        action = "saved to your shortlist" if status == 'Saved' else "marked as Applied"
        msg = f"You have {action} for {title} at {company}."

        self.create_notification(
            user_id=user_id,
            title=f"Application {status}: {company}",
            message=msg,
            notification_type='application_created',
            related_record_id=application.id,
            related_type='application',
            action_url='applications.html',
            email_subject=f"InternAI - Application {status} for {title}",
            email_context={
                'title': f"Application {status}",
                'message': msg,
                'details': {
                    'Company': company,
                    'Position': title,
                    'Status': status,
                    'Date': application.created_at.strftime('%b %d, %Y')
                }
            }
        )

    def notify_application_status_changed(self, user_id: int, application: InternshipApplication, old_status: str):
        """Notifies student of application milestone transitions (e.g., Interview, Selected, Rejected)."""
        intern = application.internship
        company = intern.company if intern else "Company"
        title = intern.title if intern else "Internship Role"
        new_status = application.status

        if old_status == new_status:
            return

        msg = f"Your application for {title} at {company} moved from '{old_status}' to '{new_status}'."
        if new_status == 'Selected':
            msg = f"Congratulations! You have been selected for {title} at {company}!"
        elif new_status == 'Rejected':
            msg = f"Your application for {title} at {company} has been closed (Rejected). Keep applying and refining your skill profile!"

        self.create_notification(
            user_id=user_id,
            title=f"Application Update: {new_status} ({company})",
            message=msg,
            notification_type='application_status',
            related_record_id=application.id,
            related_type='application',
            action_url='applications.html',
            email_subject=f"InternAI - Application Status Updated: {new_status}",
            email_context={
                'title': f"Application Status: {new_status}",
                'message': msg,
                'details': {
                    'Company': company,
                    'Position': title,
                    'Previous Status': old_status,
                    'Current Status': new_status
                }
            }
        )

    # =========================================================================
    # 5. Smart Reminders (Deadlines, Interviews, Learning Roadmaps)
    # =========================================================================
    def check_deadline_reminders(self) -> int:
        """
        Scans upcoming internship deadlines (7d, 3d, 1d) for students who
        saved or have high ML recommendations for the position.
        Prevents duplicate alerts via NotificationEvent.
        """
        now = utc_now()
        reminders_sent = 0

        # Find internships with deadlines within the next 8 days
        upcoming_internships = Internship.query.filter(
            Internship.application_deadline.isnot(None),
            Internship.application_deadline > now,
            Internship.application_deadline <= now + timedelta(days=8)
        ).all()

        for intern in upcoming_internships:
            dl = intern.application_deadline
            if dl.tzinfo is None:
                dl = dl.replace(tzinfo=timezone.utc)
            delta = dl - now
            days_left = int(round(delta.total_seconds() / 86400.0))

            # Determine reminder tier
            tier = None
            if days_left == 7:
                tier = 7
            elif days_left == 3:
                tier = 3
            elif days_left <= 1:
                tier = 1

            if not tier:
                continue

            # Find relevant students (saved in application tracker or recommended >= 70%)
            student_ids = set()
            apps = InternshipApplication.query.filter_by(internship_id=intern.id).all()
            for a in apps:
                student_ids.add(a.user_id)

            recs = Recommendation.query.filter(
                Recommendation.internship_id == intern.id,
                Recommendation.match_score >= 70.0
            ).all()
            for r in recs:
                student_ids.add(r.user_id)

            for uid in student_ids:
                event_key = f"deadline:{uid}:{intern.id}:{tier}d"
                if NotificationEvent.query.filter_by(event_key=event_key).first():
                    continue

                # Record event to prevent duplicates
                event = NotificationEvent(user_id=uid, event_key=event_key)
                db.session.add(event)
                db.session.commit()

                # Dispatch notification
                urgency = f"{tier} day{'s' if tier > 1 else ''}"
                msg = f"Application deadline for {intern.title} at {intern.company} expires in {urgency} ({dl.strftime('%b %d, %Y')})."
                self.create_notification(
                    user_id=uid,
                    title=f"Deadline Alert: {intern.company} ({urgency} left)",
                    message=msg,
                    notification_type='deadline_reminder',
                    related_record_id=intern.id,
                    related_type='internship',
                    action_url='recommendations.html',
                    email_subject=f"InternAI Reminder - {intern.title} Deadline in {urgency}",
                    email_context={
                        'title': f"Deadline Approaching ({urgency})",
                        'message': msg,
                        'details': {
                            'Company': intern.company,
                            'Role': intern.title,
                            'Deadline': dl.strftime('%B %d, %Y'),
                            'Time Left': urgency
                        }
                    }
                )
                reminders_sent += 1

        return reminders_sent

    def check_interview_reminders(self) -> int:
        """
        Generates reminders 24 hours and 1 hour before scheduled interviews.
        Uses idempotency ledger to avoid duplicates.
        """
        now = utc_now()
        reminders_sent = 0

        # Query all scheduled interviews
        apps = InternshipApplication.query.filter(
            InternshipApplication.status == 'Interview Scheduled',
            InternshipApplication.interview_date.isnot(None),
            InternshipApplication.interview_date > now
        ).all()

        for a in apps:
            idt = a.interview_date
            if idt.tzinfo is None:
                idt = idt.replace(tzinfo=timezone.utc)
            delta = idt - now
            hours_left = delta.total_seconds() / 3600.0

            tier = None
            if 22.0 <= hours_left <= 25.0:
                tier = '24h'
            elif 0.2 <= hours_left <= 1.5:
                tier = '1h'

            if not tier:
                continue

            event_key = f"interview:{a.user_id}:{a.id}:{tier}"
            if NotificationEvent.query.filter_by(event_key=event_key).first():
                continue

            event = NotificationEvent(user_id=a.user_id, event_key=event_key)
            db.session.add(event)
            db.session.commit()

            intern = a.internship
            company = intern.company if intern else "Company"
            title = intern.title if intern else "Role"
            time_str = "in 24 hours" if tier == '24h' else "in approximately 1 hour"
            msg = f"Your interview for {title} at {company} is scheduled {time_str} on {idt.strftime('%b %d at %I:%M %p')}."

            self.create_notification(
                user_id=a.user_id,
                title=f"Upcoming Interview: {company} ({tier})",
                message=msg,
                notification_type='interview_reminder',
                related_record_id=a.id,
                related_type='application',
                action_url='applications.html',
                email_subject=f"InternAI - Interview Reminder: {company} ({tier})",
                email_context={
                    'title': f"Upcoming Interview {time_str}",
                    'message': msg,
                    'details': {
                        'Company': company,
                        'Position': title,
                        'Date & Time': idt.strftime('%B %d, %Y at %I:%M %p UTC'),
                        'Interview Notes': a.notes or 'Review your technical skills and resume.'
                    }
                }
            )
            reminders_sent += 1

        return reminders_sent

    def check_learning_roadmap_reminders(self) -> int:
        """
        Sends gentle reminders for active learning roadmaps with incomplete modules
        (throttled to at most once per week per roadmap).
        """
        now = utc_now()
        reminders_sent = 0
        week_str = now.strftime('%Y-W%W')

        roadmaps = LearningRoadmap.query.filter(LearningRoadmap.completion_percentage < 100.0).all()
        for r in roadmaps:
            pending_modules = [m for m in r.modules if m.status in ('Pending', 'In Progress')]
            if not pending_modules:
                continue

            event_key = f"roadmap_reminder:{r.user_id}:{r.id}:{week_str}"
            if NotificationEvent.query.filter_by(event_key=event_key).first():
                continue

            event = NotificationEvent(user_id=r.user_id, event_key=event_key)
            db.session.add(event)
            db.session.commit()

            next_mod = pending_modules[0]
            msg = f"Continue your roadmap '{r.title}'. Your next module is '{next_mod.title}'."

            self.create_notification(
                user_id=r.user_id,
                title=f"Roadmap Milestone: {next_mod.title}",
                message=msg,
                notification_type='roadmap_reminder',
                related_record_id=r.id,
                related_type='roadmap',
                action_url='roadmap.html',
                email_subject=f"InternAI - Continue Learning: {next_mod.title}",
                email_context={
                    'title': f"Learning Roadmap Progress",
                    'message': msg,
                    'details': {
                        'Roadmap': r.title,
                        'Next Module': next_mod.title,
                        'Modules Remaining': len(pending_modules)
                    }
                }
            )
            reminders_sent += 1

        return reminders_sent

    # =========================================================================
    # 6. Admin Broadcast Announcements
    # =========================================================================
    def broadcast_announcement(self, announcement_id: int) -> int:
        """Publishes an announcement to all active students."""
        ann = db.session.get(Announcement, announcement_id)
        if not ann or not ann.is_active:
            raise ValueError(f"Announcement #{announcement_id} not found or inactive.")

        students = User.query.filter_by(role='student', is_active=True).all()
        dispatched_count = 0

        for s in students:
            self.create_notification(
                user_id=s.id,
                title=f"Announcement: {ann.title}",
                message=ann.content,
                notification_type='announcement',
                related_record_id=ann.id,
                related_type='announcement',
                action_url='notifications.html',
                email_subject=f"[InternAI Announcement] {ann.title}",
                email_context={
                    'title': ann.title,
                    'message': ann.content,
                    'details': {
                        'Priority': ann.priority,
                        'Author': ann.author.full_name if ann.author else 'System Admin',
                        'Published': ann.created_at.strftime('%b %d, %Y')
                    }
                }
            )
            dispatched_count += 1

        return dispatched_count

    def run_all_scheduled_checks(self) -> Dict[str, int]:
        """Runs deadline checks, interview checks, and roadmap reminders in one execution."""
        deadlines = self.check_deadline_reminders()
        interviews = self.check_interview_reminders()
        roadmaps = self.check_learning_roadmap_reminders()
        return {
            'deadlines_triggered': deadlines,
            'interviews_triggered': interviews,
            'roadmaps_triggered': roadmaps,
            'total_alerts_dispatched': deadlines + interviews + roadmaps
        }
