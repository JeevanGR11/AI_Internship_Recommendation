"""
InternAI - Phase 12 Application Tracking System Test Suite
Validates:
1. InternshipApplication Model & Constraints:
   - Statuses and stage progression indexing
   - Unique student-internship constraint
   - Serialized dictionary structure
2. ApplicationService Business Logic:
   - Shortlisting / Saving internships
   - Direct Application submission
   - Duplicate prevention & seamless status upgrade
   - Application status updates & interview scheduling
   - Ownership isolation (Student A vs Student B)
   - Quantitative funnel metrics & chart datasets
   - Interview calendar & deadline event tracking
3. RESTful API Endpoints:
   - GET /api/applications (filtering, search, pagination)
   - POST /api/applications
   - GET /api/applications/<id>
   - PUT /api/applications/<id>
   - DELETE /api/applications/<id>
   - GET /api/applications/stats
   - GET /api/applications/calendar
   - Strict session protection & cross-tenant access control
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
    db, User, StudentProfile, Internship,
    InternshipApplication, VALID_STATUSES, STATUS_PROGRESS_INDEX
)
from services import ApplicationService


class ApplicationTrackingTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase12_applications.db')
        if os.path.exists(cls.test_db_path):
            try:
                os.remove(cls.test_db_path)
            except Exception:
                pass

        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase12_test_secret_key'
        })
        cls.client = cls.app.test_client()
        cls.service = ApplicationService()

        with cls.app.app_context():
            db.create_all()

            # Seed Student 1 (Primary User)
            s1 = User(
                full_name='Maya Lin',
                email='maya.lin@test.internai.com',
                role='student'
            )
            s1.set_password('Password123!')
            db.session.add(s1)
            db.session.flush()

            # Seed Student 2 (Secondary User for Multi-Tenant Isolation)
            s2 = User(
                full_name='Kevin Patel',
                email='kevin.patel@test.internai.com',
                role='student'
            )
            s2.set_password('Password123!')
            db.session.add(s2)
            db.session.flush()

            # Seed Internships
            i1 = Internship(
                title='Machine Learning Engineer Intern',
                company='DeepMind Robotics',
                location='San Francisco, CA',
                internship_type='Hybrid',
                stipend='$55/hr',
                domain='Machine Learning',
                description='Develop computer vision and reinforcement learning algorithms.',
                application_deadline=datetime.now(timezone.utc) + timedelta(days=20)
            )
            i2 = Internship(
                title='Full Stack Developer Intern',
                company='CloudTech Inc',
                location='Remote',
                internship_type='Remote',
                stipend='$40/hr',
                domain='Web Development',
                description='Build React and Flask microservices.',
                application_deadline=datetime.now(timezone.utc) + timedelta(days=15)
            )
            i3 = Internship(
                title='Data Science Intern',
                company='FinTech Global',
                location='New York, NY',
                internship_type='Onsite',
                stipend='$50/hr',
                domain='Data Science',
                description='Statistical modeling and predictive forecasting.',
                application_deadline=datetime.now(timezone.utc) - timedelta(days=5)  # Expired
            )
            db.session.add_all([i1, i2, i3])
            db.session.commit()

            cls.student1_id = s1.id
            cls.student2_id = s2.id
            cls.internship1_id = i1.id
            cls.internship2_id = i2.id
            cls.internship3_id = i3.id

    @classmethod
    def tearDownClass(cls):
        try:
            if os.path.exists(cls.test_db_path):
                os.remove(cls.test_db_path)
        except Exception:
            pass

    def setUp(self):
        # Clear applications and session before each test
        with self.app.app_context():
            InternshipApplication.query.delete()
            db.session.commit()
        with self.client.session_transaction() as sess:
            sess.clear()

    # =========================================================================
    # 1. Model & Enum Tests
    # =========================================================================
    def test_model_valid_statuses_and_stage_indexing(self):
        """Validates all 8 defined lifecycle statuses and their stage indices."""
        expected = [
            'Saved', 'Applied', 'Assessment', 'Interview Scheduled',
            'Interview Completed', 'Selected', 'Rejected', 'Withdrawn'
        ]
        self.assertEqual(VALID_STATUSES, expected)

        # Check stage progression indices
        self.assertEqual(STATUS_PROGRESS_INDEX['Saved'], 1)
        self.assertEqual(STATUS_PROGRESS_INDEX['Applied'], 2)
        self.assertEqual(STATUS_PROGRESS_INDEX['Assessment'], 3)
        self.assertEqual(STATUS_PROGRESS_INDEX['Interview Scheduled'], 4)
        self.assertEqual(STATUS_PROGRESS_INDEX['Interview Completed'], 4)
        self.assertEqual(STATUS_PROGRESS_INDEX['Selected'], 5)
        self.assertEqual(STATUS_PROGRESS_INDEX['Rejected'], 5)

    def test_model_creation_and_serialization(self):
        """Tests creating an application model and verifying dictionary representation."""
        with self.app.app_context():
            app = InternshipApplication(
                user_id=self.student1_id,
                internship_id=self.internship1_id,
                status='Saved',
                notes='Referred by alumni on LinkedIn'
            )
            db.session.add(app)
            db.session.commit()

            app_dict = app.to_dict()
            self.assertEqual(app_dict['status'], 'Saved')
            self.assertEqual(app_dict['stage_index'], 1)
            self.assertEqual(app_dict['notes'], 'Referred by alumni on LinkedIn')
            self.assertEqual(app_dict['internship']['title'], 'Machine Learning Engineer Intern')

    # =========================================================================
    # 2. Service Layer Unit Tests
    # =========================================================================
    def test_service_create_and_shortlist_application(self):
        """Tests shortlisting an internship and transitioning it to Applied."""
        with self.app.app_context():
            # 1. Shortlist
            result = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={
                    'internship_id': self.internship1_id,
                    'status': 'Saved',
                    'notes': 'Bookmarked from ML recommendations'
                }
            )
            self.assertEqual(result['status'], 'Saved')
            self.assertEqual(result['stage_index'], 1)

            # 2. Duplicate prevention & status transition
            updated = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={
                    'internship_id': self.internship1_id,
                    'status': 'Applied',
                    'notes': 'Submitted application form'
                }
            )
            self.assertEqual(updated['id'], result['id'])
            self.assertEqual(updated['status'], 'Applied')
            self.assertEqual(updated['stage_index'], 2)
            self.assertIn('Bookmarked', updated['notes'])
            self.assertIn('Submitted', updated['notes'])
            self.assertIsNotNone(updated['application_date'])

    def test_service_update_status_and_schedule_interview(self):
        """Tests progressing application through stages and logging interview date."""
        with self.app.app_context():
            created = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={
                    'internship_id': self.internship2_id,
                    'status': 'Applied'
                }
            )
            app_id = created['id']

            # Schedule Interview
            interview_time = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
            updated = self.service.update_application(
                user_id=self.student1_id,
                application_id=app_id,
                data={
                    'status': 'Interview Scheduled',
                    'interview_date': interview_time,
                    'notes': 'Technical round on system design',
                    'interview_feedback': 'Focus on microservices and caching.'
                }
            )

            self.assertEqual(updated['status'], 'Interview Scheduled')
            self.assertEqual(updated['stage_index'], 4)
            self.assertIsNotNone(updated['interview_date'])
            self.assertEqual(updated['interview_feedback'], 'Focus on microservices and caching.')

    def test_service_ownership_enforcement(self):
        """Ensures Student 2 cannot access, update, or delete Student 1's application."""
        with self.app.app_context():
            created = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Applied'}
            )
            app_id = created['id']

            # Student 2 tries to read Student 1's application
            with self.assertRaises(ValueError):
                self.service.get_application_by_id(user_id=self.student2_id, application_id=app_id)

            # Student 2 tries to update Student 1's application
            with self.assertRaises(ValueError):
                self.service.update_application(
                    user_id=self.student2_id,
                    application_id=app_id,
                    data={'status': 'Selected'}
                )

            # Student 2 tries to delete Student 1's application
            with self.assertRaises(ValueError):
                self.service.delete_application(user_id=self.student2_id, application_id=app_id)

    def test_service_delete_application(self):
        """Tests successful deletion of an application by its owner."""
        with self.app.app_context():
            created = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Saved'}
            )
            app_id = created['id']

            success = self.service.delete_application(user_id=self.student1_id, application_id=app_id)
            self.assertTrue(success)

            # Verifying deletion
            with self.assertRaises(ValueError):
                self.service.get_application_by_id(user_id=self.student1_id, application_id=app_id)

    def test_service_get_application_stats_and_funnel(self):
        """Validates quantitative metrics and Chart.js aggregation."""
        with self.app.app_context():
            # Seed 3 applications with different stages
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Interview Scheduled'}
            )
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship2_id, 'status': 'Selected'}
            )
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship3_id, 'status': 'Saved'}
            )

            stats = self.service.get_application_stats(user_id=self.student1_id)
            self.assertEqual(stats['total_tracked'], 3)
            self.assertEqual(stats['total_saved'], 1)
            self.assertEqual(stats['total_applied'], 2)  # Interview + Selected are in applied funnel
            self.assertEqual(stats['interviews_scheduled'], 1)
            self.assertEqual(stats['total_selected'], 1)
            self.assertIn('status_distribution_chart', stats)
            self.assertIn('monthly_activity_chart', stats)

    def test_service_get_application_calendar(self):
        """Validates upcoming interviews and application deadline tracking."""
        with self.app.app_context():
            future_interview = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={
                    'internship_id': self.internship1_id,
                    'status': 'Interview Scheduled',
                    'interview_date': future_interview
                }
            )

            calendar = self.service.get_application_calendar(user_id=self.student1_id)
            self.assertEqual(len(calendar['upcoming_interviews']), 1)
            self.assertEqual(calendar['upcoming_interviews'][0]['company'], 'DeepMind Robotics')
            self.assertGreaterEqual(len(calendar['application_deadlines']), 1)

    # =========================================================================
    # 3. REST API Endpoint Tests
    # =========================================================================
    def test_api_unauthorized_access(self):
        """Ensures anonymous requests are rejected."""
        res = self.client.get('/api/applications')
        self.assertEqual(res.status_code, 401)

        res_post = self.client.post('/api/applications', json={'internship_id': self.internship1_id})
        self.assertEqual(res_post.status_code, 401)

    def test_api_list_applications_with_filters_and_search(self):
        """Tests GET /api/applications with query params."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        # Seed data
        with self.app.app_context():
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Applied', 'notes': 'Deep learning team'}
            )
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship2_id, 'status': 'Saved', 'notes': 'Frontend role'}
            )

        # 1. List all
        res = self.client.get('/api/applications')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['total'], 2)

        # 2. Filter by status 'Saved'
        res_saved = self.client.get('/api/applications?status=Saved')
        self.assertEqual(res_saved.status_code, 200)
        data_saved = res_saved.get_json()
        self.assertEqual(data_saved['total'], 1)
        self.assertEqual(data_saved['applications'][0]['status'], 'Saved')

        # 3. Search by term 'Deep learning'
        res_search = self.client.get('/api/applications?search=DeepMind')
        self.assertEqual(res_search.status_code, 200)
        data_search = res_search.get_json()
        self.assertEqual(data_search['total'], 1)
        self.assertEqual(data_search['applications'][0]['internship']['company'], 'DeepMind Robotics')

    def test_api_create_and_update_application(self):
        """Tests POST /api/applications and PUT /api/applications/<id>."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        # 1. Create
        post_res = self.client.post('/api/applications', json={
            'internship_id': self.internship1_id,
            'status': 'Applied',
            'notes': 'Submitted via university referral'
        })
        self.assertEqual(post_res.status_code, 201)
        post_data = post_res.get_json()
        self.assertTrue(post_data['success'])
        app_id = post_data['application']['id']

        # 2. Update
        put_res = self.client.put(f'/api/applications/{app_id}', json={
            'status': 'Interview Scheduled',
            'notes': 'Round 1 confirmed'
        })
        self.assertEqual(put_res.status_code, 200)
        put_data = put_res.get_json()
        self.assertEqual(put_data['application']['status'], 'Interview Scheduled')
        self.assertEqual(put_data['application']['notes'], 'Round 1 confirmed')

    def test_api_get_and_delete_application(self):
        """Tests GET /api/applications/<id> and DELETE /api/applications/<id>."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        with self.app.app_context():
            created = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship2_id, 'status': 'Assessment'}
            )
            app_id = created['id']

        # Get
        get_res = self.client.get(f'/api/applications/{app_id}')
        self.assertEqual(get_res.status_code, 200)
        self.assertEqual(get_res.get_json()['application']['status'], 'Assessment')

        # Delete
        del_res = self.client.delete(f'/api/applications/{app_id}')
        self.assertEqual(del_res.status_code, 200)

        # Confirm 404
        get_res2 = self.client.get(f'/api/applications/{app_id}')
        self.assertEqual(get_res2.status_code, 404)

    def test_api_stats_and_calendar_endpoints(self):
        """Tests GET /api/applications/stats and GET /api/applications/calendar."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        with self.app.app_context():
            self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Selected'}
            )

        # Stats
        stats_res = self.client.get('/api/applications/stats')
        self.assertEqual(stats_res.status_code, 200)
        stats_data = stats_res.get_json()
        self.assertTrue(stats_data['success'])
        self.assertEqual(stats_data['stats']['total_selected'], 1)

        # Calendar
        cal_res = self.client.get('/api/applications/calendar')
        self.assertEqual(cal_res.status_code, 200)
        cal_data = cal_res.get_json()
        self.assertTrue(cal_data['success'])
        self.assertIn('upcoming_interviews', cal_data['calendar'])


    def test_api_invalid_status_rejection(self):
        """Tests that invalid status strings are rejected with 400 Bad Request."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        with self.app.app_context():
            created = self.service.create_or_save_application(
                user_id=self.student1_id,
                data={'internship_id': self.internship1_id, 'status': 'Applied'}
            )
            app_id = created['id']

        res = self.client.put(f'/api/applications/{app_id}', json={'status': 'InvalidFakeStatus'})
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Invalid status', data['error'])

    def test_api_pagination_bounds(self):
        """Tests pagination parameters and total pages calculation."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.student1_id

        with self.app.app_context():
            self.service.create_or_save_application(user_id=self.student1_id, data={'internship_id': self.internship1_id, 'status': 'Applied'})
            self.service.create_or_save_application(user_id=self.student1_id, data={'internship_id': self.internship2_id, 'status': 'Saved'})
            self.service.create_or_save_application(user_id=self.student1_id, data={'internship_id': self.internship3_id, 'status': 'Assessment'})

        res = self.client.get('/api/applications?page=2&per_page=1')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['total'], 3)
        self.assertEqual(data['pages'], 3)
        self.assertEqual(data['page'], 2)
        self.assertEqual(len(data['applications']), 1)


if __name__ == '__main__':
    unittest.main()
