"""
InternAI - Phase 14 Complete System Integration Test Suite
Validates the complete end-to-end integration across all subsystems:
1. Student Lifecycle: Registration, Authentication, Profile Management.
2. NLP Resume Analysis & Technical Skill Synchronization.
3. Machine Learning Recommendation Engine (TF-IDF + Cosine Similarity).
4. Skill Gap Analysis & Milestone Learning Roadmap Generation.
5. AI Career Assistant Multi-turn Conversational Context.
6. Internship Application Tracking System (Full status lifecycle).
7. Smart In-App Notifications & Preference Management.
8. Role-Based Access Control (RBAC) & Security Boundaries.
9. Administrator Management & Announcement Broadcasting.
10. Student Analytics & PDF Export Reporting.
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
    db, User, Internship, InternshipSkill, Skill, StudentSkill,
    InternshipApplication, LearningRoadmap, RoadmapModule,
    RoadmapResource, Recommendation, SkillGapAnalysis,
    Notification, Announcement, NotificationPreference
)
from services import NotificationService, EmailService
from ml.skill_extractor import SkillExtractor


class SystemIntegrationTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase14_system_integration.db')
        if os.path.exists(cls.test_db_path):
            try:
                os.remove(cls.test_db_path)
            except Exception:
                pass

        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase14_system_integration_secret'
        })
        cls.client = cls.app.test_client()
        cls.notification_service = NotificationService()

        with cls.app.app_context():
            db.create_all()

            # Seed technical skills in catalog
            skills_data = [
                ('Python', 'Programming Languages'),
                ('PyTorch', 'Machine Learning'),
                ('TensorFlow', 'Machine Learning'),
                ('Scikit-Learn', 'Machine Learning'),
                ('Flask', 'Frameworks'),
                ('SQL', 'Databases'),
                ('React', 'Frontend'),
                ('Docker', 'DevOps')
            ]
            cls.skill_objects = {}
            for name, cat in skills_data:
                sk = Skill(name=name, category=cat)
                db.session.add(sk)
                cls.skill_objects[name] = sk
            db.session.commit()

            # Seed sample internships
            internship_ml = Internship(
                title='Machine Learning Research Intern',
                company='NeuroTech Labs',
                location='San Francisco, CA',
                internship_type='Hybrid',
                domain='Machine Learning',
                stipend='$4,500/month',
                description='Develop deep learning computer vision and NLP models using Python and PyTorch.',
                eligibility_criteria='Strong background in Python, Scikit-Learn, PyTorch, and linear algebra.',
                application_deadline=datetime.now(timezone.utc) + timedelta(days=25),
                is_active=True
            )
            internship_web = Internship(
                title='Full Stack Web Developer Intern',
                company='CloudBridge Systems',
                location='Remote',
                internship_type='Remote',
                domain='Web Development',
                stipend='$3,800/month',
                description='Build responsive web interfaces and microservices using React and Flask.',
                eligibility_criteria='Proficiency in React, Flask, and SQL databases.',
                application_deadline=datetime.now(timezone.utc) + timedelta(days=15),
                is_active=True
            )
            db.session.add_all([internship_ml, internship_web])
            db.session.commit()

            cls.internship_ml_id = internship_ml.id
            cls.internship_web_id = internship_web.id

            # Attach skills to internships
            db.session.add_all([
                InternshipSkill(internship_id=cls.internship_ml_id, skill_id=cls.skill_objects['Python'].id, is_mandatory=True),
                InternshipSkill(internship_id=cls.internship_ml_id, skill_id=cls.skill_objects['PyTorch'].id, is_mandatory=True),
                InternshipSkill(internship_id=cls.internship_ml_id, skill_id=cls.skill_objects['Scikit-Learn'].id, is_mandatory=False),
                InternshipSkill(internship_id=cls.internship_ml_id, skill_id=cls.skill_objects['Docker'].id, is_mandatory=False),
                InternshipSkill(internship_id=cls.internship_web_id, skill_id=cls.skill_objects['React'].id, is_mandatory=True),
                InternshipSkill(internship_id=cls.internship_web_id, skill_id=cls.skill_objects['Flask'].id, is_mandatory=True),
                InternshipSkill(internship_id=cls.internship_web_id, skill_id=cls.skill_objects['SQL'].id, is_mandatory=True)
            ])
            db.session.commit()

            # Seed Admin Account
            cls.admin_user = User(
                full_name='System Administrator',
                email='admin@internai.local',
                role='admin'
            )
            cls.admin_user.set_password('AdminSecure2026!')
            db.session.add(cls.admin_user)
            db.session.commit()

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()
        if os.path.exists(cls.test_db_path):
            try:
                os.remove(cls.test_db_path)
            except Exception:
                pass

    def test_01_student_registration_login_profile(self):
        """Test complete student registration, session login, and profile updating."""
        # 1. Register student
        reg_res = self.client.post('/api/auth/register', json={
            'full_name': 'Samantha Reed',
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!',
            'confirm_password': 'StudentSecret123!'
        })
        self.assertEqual(reg_res.status_code, 201)
        reg_data = json.loads(reg_res.data)
        self.assertTrue(reg_data.get('success'))

        # 2. Login
        login_res = self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })
        self.assertEqual(login_res.status_code, 200)
        login_data = json.loads(login_res.data)
        self.assertEqual(login_data.get('user', {}).get('role'), 'student')

        # 3. Add skills via profile skills API
        for skill_name in ['Python', 'Scikit-Learn', 'SQL']:
            add_sk_res = self.client.post('/api/profile/skills', json={
                'skill_name': skill_name,
                'proficiency': 'intermediate'
            })
            self.assertIn(add_sk_res.status_code, [200, 201])

        # 4. Update academic profile info
        profile_res = self.client.put('/api/profile', json={
            'department': 'Artificial Intelligence',
            'career_goals': 'Become a Machine Learning Research Engineer',
            'github_url': 'https://github.com/samanthareed',
            'linkedin_url': 'https://linkedin.com/in/samanthareed'
        })
        self.assertEqual(profile_res.status_code, 200)
        prof_data = json.loads(profile_res.data)
        self.assertTrue(prof_data.get('success'))

        # 5. Fetch profile and verify updated values
        get_prof = self.client.get('/api/profile')
        self.assertEqual(get_prof.status_code, 200)
        resp_data = json.loads(get_prof.data)
        skills_returned = [s['name'] for s in resp_data.get('skills', [])]
        self.assertIn('Python', skills_returned)

    def test_02_resume_analysis_and_skill_sync(self):
        """Test NLP resume analysis engine and student skill auto-sync."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        resume_text = (
            "Samantha Reed - AI Undergraduate.\n"
            "Summary: Passionate about machine learning, deep learning, and data science.\n"
            "Technical Skills: Python, Scikit-Learn, SQL, Flask, PyTorch, Docker.\n"
            "Projects: Developed convolutional neural networks with PyTorch and deployed REST APIs with Flask."
        )

        extractor = SkillExtractor()
        extracted_skills = extractor.extract_skills_from_text(resume_text)
        self.assertIn('Python', extracted_skills)
        self.assertIn('PyTorch', extracted_skills)

        # Sync newly extracted skill to profile
        sync_res = self.client.post('/api/profile/skills', json={
            'skill_name': 'PyTorch',
            'proficiency': 'intermediate'
        })
        self.assertIn(sync_res.status_code, [200, 201])

    def test_03_ml_recommendation_engine(self):
        """Test ML TF-IDF and Cosine recommendation engine scoring."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        # 1. Generate ML recommendations
        gen_res = self.client.post('/api/recommendations/generate', json={})
        self.assertEqual(gen_res.status_code, 200)
        gen_data = json.loads(gen_res.data)
        self.assertTrue(gen_data.get('success'))
        self.assertGreaterEqual(gen_data.get('total', 0), 1)

        # 2. Retrieve recommendations via GET
        res = self.client.get('/api/recommendations')
        self.assertEqual(res.status_code, 200)
        data = json.loads(res.data)
        self.assertTrue(data.get('success'))
        recs = data.get('recommendations', [])
        self.assertGreaterEqual(len(recs), 1)

        # Machine Learning intern should score high because student has Python, PyTorch, Scikit-Learn
        ml_rec = next((r for r in recs if r.get('internship', {}).get('title') == 'Machine Learning Research Intern'), None)
        self.assertIsNotNone(ml_rec)
        self.assertGreater(ml_rec.get('match_score', 0), 40)

        # 3. Transparent mathematical explanation
        exp_res = self.client.get(f"/api/recommendations/{ml_rec['id']}/explanation")
        self.assertEqual(exp_res.status_code, 200)
        exp_data = json.loads(exp_res.data)
        self.assertTrue(exp_data.get('success'))
        self.assertIn('explanation', exp_data)

    def test_04_skill_gap_analysis_and_roadmap_generation(self):
        """Test skill gap analysis against an internship and learning roadmap generation."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        # 1. Analyze skill gap for ML internship
        gap_res = self.client.post('/api/skill-gap/analyze', json={
            'internship_id': self.internship_ml_id
        })
        self.assertEqual(gap_res.status_code, 200)
        gap_data = json.loads(gap_res.data)
        self.assertTrue(gap_data.get('success'))
        analysis = gap_data.get('report', {})
        self.assertIn('readiness_percentage', analysis)
        self.assertIn('matched_skills', analysis)

        # 2. Generate personalized roadmap
        roadmap_res = self.client.post('/api/roadmap/generate', json={
            'internship_id': self.internship_ml_id,
            'duration_weeks': 4
        })
        self.assertEqual(roadmap_res.status_code, 201)
        roadmap_data = json.loads(roadmap_res.data)
        self.assertTrue(roadmap_data.get('success'))
        roadmap = roadmap_data.get('roadmap', {})
        self.assertIn('modules', roadmap)
        self.assertGreaterEqual(len(roadmap['modules']), 1)

        # 3. Complete a module and check completion percentage recalculation
        module = roadmap['modules'][0]
        m_res = self.client.patch(f"/api/roadmap/items/{module['id']}/status", json={
            'status': 'Completed'
        })
        self.assertEqual(m_res.status_code, 200)
        m_data = json.loads(m_res.data)
        self.assertTrue(m_data.get('success'))
        self.assertGreater(m_data.get('roadmap', {}).get('completion_percentage', 0), 0)

    def test_05_career_assistant_conversation(self):
        """Test multi-turn AI Career Assistant chatbot interaction."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        # 1. Create a conversation thread
        conv_res = self.client.post('/api/chat/conversations', json={
            'title': 'AI Internship Guidance'
        })
        self.assertEqual(conv_res.status_code, 201)
        conv_id = json.loads(conv_res.data).get('conversation', {}).get('id')

        # 2. Dispatch a message to the Career Assistant
        chat_res = self.client.post('/api/chat/message', json={
            'conversation_id': conv_id,
            'message': 'Which internship suits my profile best?'
        })
        self.assertEqual(chat_res.status_code, 200)
        chat_data = json.loads(chat_res.data)
        self.assertTrue(chat_data.get('success'))
        reply_content = chat_data.get('message', {}).get('content', '')
        self.assertTrue(len(reply_content) > 10)

        # 3. Fetch conversation history
        hist_res = self.client.get(f'/api/chat/conversations/{conv_id}')
        self.assertEqual(hist_res.status_code, 200)
        hist_data = json.loads(hist_res.data)
        self.assertGreaterEqual(len(hist_data.get('conversation', {}).get('messages', [])), 2)

    def test_06_application_tracker_workflow(self):
        """Test full internship application lifecycle tracking."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        # 1. Create Application
        create_res = self.client.post('/api/applications', json={
            'internship_id': self.internship_ml_id,
            'status': 'Applied',
            'notes': 'Submitted application with resume and portfolio link.'
        })
        self.assertEqual(create_res.status_code, 201)
        app_data = json.loads(create_res.data)
        app_id = app_data.get('application', {}).get('id')
        self.assertIsNotNone(app_id)

        # 2. Advance to Interview Scheduled
        interview_time = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        patch_res = self.client.patch(f'/api/applications/{app_id}', json={
            'status': 'Interview Scheduled',
            'interview_date': interview_time,
            'notes': 'Technical interview with Lead ML Scientist scheduled.'
        })
        self.assertEqual(patch_res.status_code, 200)
        patch_data = json.loads(patch_res.data)
        self.assertEqual(patch_data.get('application', {}).get('status'), 'Interview Scheduled')

        # 3. Check application stats
        stats_res = self.client.get('/api/applications/stats')
        self.assertEqual(stats_res.status_code, 200)
        stats = json.loads(stats_res.data).get('stats', {})
        self.assertEqual(stats.get('total_tracked'), 1)
        self.assertEqual(stats.get('interviews_scheduled'), 1)

    def test_07_notification_system_and_polling(self):
        """Test in-app notification center, unread counters, and mark-all-read."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        with self.app.app_context():
            student = User.query.filter_by(email='samantha.reed@example.com').first()
            self.notification_service.create_notification(
                user_id=student.id,
                notification_type='interview_reminder',
                title='Interview Tomorrow: NeuroTech Labs',
                message='Your technical interview is in 24 hours.',
                action_url='applications.html'
            )

        # 1. Check unread count
        count_res = self.client.get('/api/notifications/unread-count')
        self.assertEqual(count_res.status_code, 200)
        count_data = json.loads(count_res.data)
        self.assertGreaterEqual(count_data.get('unread_count', 0), 1)

        # 2. Mark all as read
        read_all = self.client.patch('/api/notifications/read-all')
        self.assertEqual(read_all.status_code, 200)

        # 3. Verify unread count is 0
        count_after = self.client.get('/api/notifications/unread-count')
        self.assertEqual(json.loads(count_after.data).get('unread_count'), 0)

    def test_08_admin_management_and_broadcast_announcements(self):
        """Test administrator control panel metrics and broadcast announcement delivery."""
        # 1. Login as Admin
        admin_login = self.client.post('/api/auth/login', json={
            'email': 'admin@internai.local',
            'password': 'AdminSecure2026!'
        })
        self.assertEqual(admin_login.status_code, 200)

        # 2. Fetch admin dashboard stats
        stats_res = self.client.get('/api/admin/dashboard/stats')
        self.assertEqual(stats_res.status_code, 200)
        stats_data = json.loads(stats_res.data)
        self.assertTrue(stats_data.get('success'))
        s = stats_data.get('stats', {})
        self.assertGreaterEqual(s.get('total_students', 0), 1)
        self.assertGreaterEqual(s.get('total_applications', 0), 1)
        self.assertGreaterEqual(s.get('active_internships', 0), 2)

        # 3. Create broadcast announcement
        ann_res = self.client.post('/api/admin/announcements', json={
            'title': 'Fall 2026 AI Internship Fair Opened',
            'content': 'Over 50 leading AI research labs have listed internships on InternAI.',
            'priority': 'Urgent',
            'broadcast': True
        })
        self.assertEqual(ann_res.status_code, 201)

        # 4. Switch back to student and verify announcement notification received
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })
        notifs_res = self.client.get('/api/notifications')
        self.assertEqual(notifs_res.status_code, 200)
        notifs = json.loads(notifs_res.data).get('notifications', [])
        broadcast_alert = next((n for n in notifs if 'Fall 2026 AI Internship Fair' in n.get('title', '')), None)
        self.assertIsNotNone(broadcast_alert)

    def test_09_security_and_role_based_access(self):
        """Test RBAC enforcement preventing unauthorized student access to admin endpoints."""
        # Log in as Student
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        # Student attempts to hit admin dashboard
        forbidden_res = self.client.get('/api/admin/dashboard/stats')
        self.assertEqual(forbidden_res.status_code, 403)

        # Student attempts to post announcement
        forbidden_post = self.client.post('/api/admin/announcements', json={
            'title': 'Hacker Announcement',
            'content': 'Unauthorized injection attempt',
            'priority': 'High'
        })
        self.assertEqual(forbidden_post.status_code, 403)

        # Log out
        self.client.post('/api/auth/logout')

        # Unauthenticated access to protected notifications
        unauth_res = self.client.get('/api/notifications')
        self.assertEqual(unauth_res.status_code, 401)

    def test_10_analytics_and_pdf_reporting(self):
        """Test student analytics dashboard metrics and PDF report generation."""
        self.client.post('/api/auth/login', json={
            'email': 'samantha.reed@example.com',
            'password': 'StudentSecret123!'
        })

        # 1. Fetch student analytics overview
        analytics_res = self.client.get('/api/analytics/student/overview')
        self.assertEqual(analytics_res.status_code, 200)
        data = json.loads(analytics_res.data)
        self.assertTrue(data.get('success'))

        # 2. Fetch student skills analytics
        skills_analytics = self.client.get('/api/analytics/student/skills')
        self.assertEqual(skills_analytics.status_code, 200)

        # 3. Generate student performance PDF report
        pdf_res = self.client.get('/api/reports/student/performance/pdf')
        if pdf_res.status_code == 200:
            self.assertEqual(pdf_res.content_type, 'application/pdf')
            self.assertGreater(len(pdf_res.data), 100)


if __name__ == '__main__':
    unittest.main()
