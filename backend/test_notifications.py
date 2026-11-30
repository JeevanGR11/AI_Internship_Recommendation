"""
InternAI - Phase 13 Smart Notifications and Email Integration Test Suite
Validates:
1. Models: Notification, NotificationEvent, Announcement, EmailDeliveryLog, NotificationPreference.
2. EmailService:
   - Configuration detection.
   - HTML template generation with InternAI branding.
   - Graceful handling of unconfigured SMTP and audit logging.
3. NotificationService:
   - In-app notification creation with preference respect.
   - Deduplication through NotificationEvent ledger.
   - Unread counters and bulk mark-all-read.
   - Deadline reminder scanning (7d, 3d, 1d).
   - Interview countdown reminders (24h, 1h).
   - Learning roadmap progress alerts.
   - Admin announcement broadcasting to all students.
4. REST APIs:
   - GET /api/notifications (with type & unread filters)
   - GET /api/notifications/unread-count
   - PATCH /api/notifications/<id>/read
   - PATCH /api/notifications/read-all
   - DELETE /api/notifications/<id>
   - GET/PUT /api/notifications/preferences
   - POST /api/notifications/run-checks
   - Admin Announcement CRUD & Broadcast (admin-only authorization)
"""

import unittest
import os
import sys
import json
from datetime import datetime, timezone, timedelta

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import (
    db, User, Internship, InternshipApplication,
    LearningRoadmap, RoadmapModule, Recommendation,
    Notification, NotificationEvent, Announcement,
    EmailDeliveryLog, NotificationPreference,
    VALID_NOTIFICATION_TYPES
)
from services import NotificationService, EmailService
from scheduler import run_manual_checks


class NotificationTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase13_notifications.db')
        if os.path.exists(cls.test_db_path):
            try:
                os.remove(cls.test_db_path)
            except Exception:
                pass

        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase13_test_secret_key'
        })
        cls.client = cls.app.test_client()
        cls.service = NotificationService()
        cls.email_service = EmailService()

        with cls.app.app_context():
            db.create_all()

            # Seed Student 1
            s1 = User(
                full_name='Maya Lin',
                email='maya.lin@test.internai.com',
                role='student'
            )
            s1.set_password('Password123!')

            # Seed Student 2
            s2 = User(
                full_name='Kevin Patel',
                email='kevin.patel@test.internai.com',
                role='student'
            )
            s2.set_password('Password123!')

            # Seed Admin User
            admin = User(
                full_name='Admin Sarah',
                email='admin.sarah@internai.local',
                role='admin'
            )
            admin.set_password('AdminPassword123!')

            db.session.add_all([s1, s2, admin])
            db.session.commit()

            cls.student1_id = s1.id
            cls.student2_id = s2.id
            cls.admin_id = admin.id

            # Seed Internships
            i1 = Internship(
                title='AI Research Intern',
                company='Anthropic Labs',
                location='San Francisco, CA',
                internship_type='Hybrid',
                stipend='$60/hr',
                domain='Machine Learning',
                description='Work on LLM alignment algorithms.',
                application_deadline=datetime.now(timezone.utc) + timedelta(days=3)  # 3 days left
            )
            i2 = Internship(
                title='Backend Cloud Engineer',
                company='ScaleOps',
                location='Remote',
                internship_type='Remote',
                stipend='$45/hr',
                domain='Cloud Computing',
                description='Kubernetes infrastructure.',
                application_deadline=datetime.now(timezone.utc) + timedelta(days=25)  # Far deadline
            )
            db.session.add_all([i1, i2])
            db.session.commit()
            cls.internship1_id = i1.id
            cls.internship2_id = i2.id

    @classmethod
    def tearDownClass(cls):
        try:
            if os.path.exists(cls.test_db_path):
                os.remove(cls.test_db_path)
        except Exception:
            pass

    def setUp(self):
        with self.app.app_context():
            Notification.query.delete()
            NotificationEvent.query.delete()
            Announcement.query.delete()
            EmailDeliveryLog.query.delete()
            InternshipApplication.query.delete()
            db.session.commit()
        with self.client.session_transaction() as sess:
            sess.clear()

    # =========================================================================
    # 1. EmailService Tests
    # =========================================================================
    def test_email_service_configuration_and_logging(self):
        """Verifies SMTP config detection and unconfigured delivery audit logging."""
        with self.app.app_context():
            status = self.email_service.get_configuration_status()
            self.assertIn('configured', status)
            self.assertIn('server', status)

            # Test dispatching email when unconfigured
            result = self.email_service.send_email(
                user_id=self.student1_id,
                recipient_email='maya.lin@test.internai.com',
                subject='Test Interview Invitation',
                template_name='interview_reminder',
                context={'student_name': 'Maya', 'message': 'Interview scheduled'}
            )
            self.assertFalse(result['sent'])

            # Verify EmailDeliveryLog entry was created honestly
            logs = EmailDeliveryLog.query.filter_by(user_id=self.student1_id).all()
            self.assertEqual(len(logs), 1)
            self.assertEqual(logs[0].status, 'Failed')
            self.assertIn('SMTP not configured', logs[0].error_message)

    def test_email_template_rendering(self):
        """Tests that the email template generates valid HTML with branding."""
        html = self.email_service._render_template(
            template_name='deadline_reminder',
            context={
                'student_name': 'Maya Lin',
                'title': 'Deadline Alert',
                'message': 'Your internship application is due soon.',
                'details': {'Company': 'Anthropic Labs', 'Days Left': '3 days'}
            },
            subject='InternAI - Deadline Alert'
        )
        self.assertIn('Intern', html)
        self.assertIn('AI', html)
        self.assertIn('Maya Lin', html)
        self.assertIn('Anthropic Labs', html)

    # =========================================================================
    # 2. NotificationService Core Tests
    # =========================================================================
    def test_notification_creation_and_preferences(self):
        """Tests creating notifications and respecting student preference toggles."""
        with self.app.app_context():
            # Default preferences should be created automatically
            pref = self.service.get_or_create_preferences(self.student1_id)
            self.assertTrue(pref.in_app_enabled)
            self.assertTrue(pref.interview_reminders)

            # Create an in-app notification
            notif = self.service.create_notification(
                user_id=self.student1_id,
                title='Welcome to InternAI',
                message='Your technical profile is ready.',
                notification_type='recommendation',
                action_url='recommendations.html'
            )
            self.assertIsNotNone(notif)
            self.assertEqual(notif['title'], 'Welcome to InternAI')
            self.assertFalse(notif['is_read'])

            # Unread count should be 1
            self.assertEqual(self.service.get_unread_count(self.student1_id), 1)

            # Disable in_app_enabled and verify notifications are suppressed
            self.service.update_preferences(self.student1_id, {'in_app_enabled': False})
            suppressed = self.service.create_notification(
                user_id=self.student1_id,
                title='Suppressed Alert',
                message='This should not be saved in-app.',
                notification_type='recommendation'
            )
            self.assertIsNone(suppressed)
            self.assertEqual(self.service.get_unread_count(self.student1_id), 1)

    def test_mark_as_read_and_bulk_read(self):
        """Tests individual and bulk read status transitions."""
        with self.app.app_context():
            n1 = self.service.create_notification(
                user_id=self.student1_id, title='Alert 1', message='Message 1', notification_type='recommendation'
            )
            n2 = self.service.create_notification(
                user_id=self.student1_id, title='Alert 2', message='Message 2', notification_type='recommendation'
            )

            self.assertEqual(self.service.get_unread_count(self.student1_id), 2)

            # Mark n1 as read
            updated = self.service.mark_as_read(self.student1_id, n1['id'])
            self.assertTrue(updated['is_read'])
            self.assertEqual(self.service.get_unread_count(self.student1_id), 1)

            # Bulk mark all as read
            bulk_count = self.service.mark_all_as_read(self.student1_id)
            self.assertEqual(bulk_count, 1)
            self.assertEqual(self.service.get_unread_count(self.student1_id), 0)

    def test_delete_notification_and_ownership_check(self):
        """Ensures Student 2 cannot read or delete Student 1's notification."""
        with self.app.app_context():
            n = self.service.create_notification(
                user_id=self.student1_id, title='Private Alert', message='Content', notification_type='recommendation'
            )

            # Student 2 tries to delete Student 1's notification
            with self.assertRaises(ValueError):
                self.service.delete_notification(user_id=self.student2_id, notification_id=n['id'])

            # Student 1 deletes successfully
            success = self.service.delete_notification(user_id=self.student1_id, notification_id=n['id'])
            self.assertTrue(success)
            self.assertEqual(self.service.get_unread_count(self.student1_id), 0)

    # =========================================================================
    # 3. Scheduled Reminders & Deduplication
    # =========================================================================
    def test_deadline_reminders_and_deduplication(self):
        """Validates that 3-day deadline reminder fires and avoids duplicate alerts."""
        with self.app.app_context():
            # Student 1 saves internship 1 (deadline is in 3 days)
            app = InternshipApplication(
                user_id=self.student1_id,
                internship_id=self.internship1_id,
                status='Saved'
            )
            db.session.add(app)
            db.session.commit()

            # First scan: should trigger 1 reminder
            triggered = self.service.check_deadline_reminders()
            self.assertEqual(triggered, 1)

            # Second scan: deduplication ledger (NotificationEvent) should prevent duplicate
            triggered_again = self.service.check_deadline_reminders()
            self.assertEqual(triggered_again, 0)

            # Confirm notification exists
            notifs = Notification.query.filter_by(user_id=self.student1_id, notification_type='deadline_reminder').all()
            self.assertEqual(len(notifs), 1)
            self.assertIn('3 days', notifs[0].message)

    def test_interview_reminders_and_deduplication(self):
        """Validates that scheduled interview alerts (24h) fire once only."""
        with self.app.app_context():
            # Application with interview in 23.5 hours
            app = InternshipApplication(
                user_id=self.student1_id,
                internship_id=self.internship2_id,
                status='Interview Scheduled',
                interview_date=datetime.now(timezone.utc) + timedelta(hours=23.5)
            )
            db.session.add(app)
            db.session.commit()

            # Run check: should trigger 1 interview alert
            triggered = self.service.check_interview_reminders()
            self.assertEqual(triggered, 1)

            # Second run: should be 0 (deduplicated)
            self.assertEqual(self.service.check_interview_reminders(), 0)

            notifs = Notification.query.filter_by(user_id=self.student1_id, notification_type='interview_reminder').all()
            self.assertEqual(len(notifs), 1)
            self.assertIn('in 24 hours', notifs[0].message)

    def test_admin_broadcast_announcements(self):
        """Tests that an announcement is dispatched to all active students."""
        with self.app.app_context():
            ann = Announcement(
                admin_id=self.admin_id,
                title='Campus Career Fair Announcement',
                content='Top tech companies visiting next week.',
                priority='High',
                is_active=True
            )
            db.session.add(ann)
            db.session.commit()

            dispatched = self.service.broadcast_announcement(ann.id)
            # Should be sent to both Student 1 and Student 2 (not admin)
            self.assertEqual(dispatched, 2)

            s1_notif = Notification.query.filter_by(user_id=self.student1_id, notification_type='announcement').first()
            self.assertIsNotNone(s1_notif)
            self.assertEqual(s1_notif.title, 'Announcement: Campus Career Fair Announcement')

    # =========================================================================
    # 4. REST API Endpoint Tests
    # =========================================================================
    def test_api_list_notifications_and_unread_count(self):
        """Tests GET /api/notifications and GET /api/notifications/unread-count."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        with self.app.app_context():
            self.service.create_notification(
                user_id=self.student1_id, title='Alert 1', message='Text 1', notification_type='application_status'
            )
            self.service.create_notification(
                user_id=self.student1_id, title='Alert 2', message='Text 2', notification_type='interview_reminder'
            )

        # 1. Unread count
        res_count = self.client.get('/api/notifications/unread-count')
        self.assertEqual(res_count.status_code, 200)
        self.assertEqual(res_count.get_json()['unread_count'], 2)

        # 2. List all
        res_list = self.client.get('/api/notifications')
        self.assertEqual(res_list.status_code, 200)
        data = res_list.get_json()
        self.assertEqual(data['total'], 2)

        # 3. Filter by type
        res_filter = self.client.get('/api/notifications?type=interviews')
        self.assertEqual(res_filter.status_code, 200)
        self.assertEqual(res_filter.get_json()['total'], 1)

    def test_api_mark_read_and_delete(self):
        """Tests PATCH /api/notifications/<id>/read and DELETE /api/notifications/<id>."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        with self.app.app_context():
            n = self.service.create_notification(
                user_id=self.student1_id, title='Test Read', message='Msg', notification_type='recommendation'
            )
            notif_id = n['id']

        # Mark Read
        patch_res = self.client.patch(f'/api/notifications/{notif_id}/read')
        self.assertEqual(patch_res.status_code, 200)
        self.assertTrue(patch_res.get_json()['notification']['is_read'])

        # Delete
        del_res = self.client.delete(f'/api/notifications/{notif_id}')
        self.assertEqual(del_res.status_code, 200)

        # Confirm 404 after deletion
        patch_res2 = self.client.patch(f'/api/notifications/{notif_id}/read')
        self.assertEqual(patch_res2.status_code, 404)

    def test_api_preferences_endpoint(self):
        """Tests GET and PUT /api/notifications/preferences."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        # GET
        get_res = self.client.get('/api/notifications/preferences')
        self.assertEqual(get_res.status_code, 200)
        self.assertTrue(get_res.get_json()['preferences']['in_app_enabled'])

        # PUT
        put_res = self.client.put('/api/notifications/preferences', json={
            'email_enabled': False,
            'interview_reminders': True
        })
        self.assertEqual(put_res.status_code, 200)
        self.assertFalse(put_res.get_json()['preferences']['email_enabled'])

    def test_api_admin_announcements_crud_and_security(self):
        """Tests admin announcements CRUD and non-admin access prohibition."""
        # Non-admin (Student) access should be 403 Forbidden
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id
            sess['role'] = 'student'

        res_forbidden = self.client.post('/api/admin/announcements', json={'title': 'Hack', 'content': 'Fail'})
        self.assertEqual(res_forbidden.status_code, 403)

        # Admin access
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.admin_id
            sess['role'] = 'admin'

        # Create & broadcast
        post_res = self.client.post('/api/admin/announcements', json={
            'title': 'Hackathon 2027 Registration Open',
            'content': 'Sign up on the dashboard.',
            'priority': 'Urgent',
            'broadcast_now': True
        })
        self.assertEqual(post_res.status_code, 201)
        ann_data = post_res.get_json()
        ann_id = ann_data['announcement']['id']
        self.assertEqual(ann_data['students_notified'], 2)

        # Update
        put_res = self.client.put(f'/api/admin/announcements/{ann_id}', json={
            'priority': 'Normal',
            'is_active': False
        })
        self.assertEqual(put_res.status_code, 200)
        self.assertEqual(put_res.get_json()['announcement']['priority'], 'Normal')

        # List
        get_res = self.client.get('/api/admin/announcements')
        self.assertEqual(get_res.status_code, 200)
        self.assertGreaterEqual(len(get_res.get_json()['announcements']), 1)

        # Delete
        del_res = self.client.delete(f'/api/admin/announcements/{ann_id}')
        self.assertEqual(del_res.status_code, 200)

    def test_scheduler_manual_checks(self):
        """Tests that the background scheduler manual runner executes cleanly."""
        result = run_manual_checks(self.app)
        self.assertEqual(result['status'], 'Completed')
        self.assertIn('results', result)


    def test_api_unauthorized_rejection(self):
        """Ensures unauthenticated access to notification endpoints returns 401."""
        res = self.client.get('/api/notifications')
        self.assertEqual(res.status_code, 401)

        res_count = self.client.get('/api/notifications/unread-count')
        self.assertEqual(res_count.status_code, 401)

    def test_api_mail_status_endpoint(self):
        """Tests GET /api/notifications/mail-status."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        res = self.client.get('/api/notifications/mail-status')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIn('mail_status', data)

    def test_application_lifecycle_notification_hooks(self):
        """Tests that creating and updating applications triggers smart notifications."""
        with self.app.app_context():
            from services import ApplicationService
            app_service = ApplicationService()

            # Create application -> triggers notify_application_created
            created = app_service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Applied'}
            )
            app_id = created['id']

            notifs = Notification.query.filter_by(
                user_id=self.student1_id,
                notification_type='application_created'
            ).all()
            self.assertEqual(len(notifs), 1)
            self.assertIn('Anthropic Labs', notifs[0].title)

            # Update status -> triggers notify_application_status_changed
            app_service.update_application(
                user_id=self.student1_id,
                application_id=app_id,
                data={'status': 'Selected'}
            )

            status_notifs = Notification.query.filter_by(
                user_id=self.student1_id,
                notification_type='application_status'
            ).all()
            self.assertEqual(len(status_notifs), 1)
            self.assertIn('Selected', status_notifs[0].title)


if __name__ == '__main__':
    unittest.main()
