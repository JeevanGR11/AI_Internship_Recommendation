"""
InternAI - Phase 10 Analytics, Reports and PDF Export Test Suite
Validates:
1. Student Analytics Endpoints:
   - GET /api/analytics/student/overview
   - GET /api/analytics/student/skills
   - GET /api/analytics/student/recommendations
   - GET /api/analytics/student/roadmap
2. Admin Analytics & Dynamic Date Filtering:
   - GET /api/analytics/admin/overview (7d, 30d, 90d, All-time)
   - GET /api/analytics/admin/trends
3. Professional ReportLab PDF Report Generation:
   - GET /api/reports/student/performance/pdf (Valid %PDF- header, 200 OK)
   - GET /api/reports/student/recommendations/pdf (Valid %PDF- header, 200 OK)
   - GET /api/reports/student/skill-gap/pdf (Valid %PDF- header, 200 OK)
   - GET /api/reports/student/roadmap/pdf (Valid %PDF- header, 200 OK)
   - GET /api/reports/admin/analytics/pdf (Valid %PDF- header, 200 OK)
4. Clean RFC 4180 CSV Data Exports:
   - GET /api/exports/student/recommendations/csv
   - GET /api/exports/student/skill-gap/csv
   - GET /api/exports/student/roadmap/csv
   - GET /api/exports/admin/students/csv (Verifies NO passwords/hashes exposed)
   - GET /api/exports/admin/internships/csv
5. Security & Role Authorization:
   - 401 for unauthenticated requests
   - 403 for student attempts on administrative reports/exports
"""

import unittest
import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap, RoadmapModule
)


class AnalyticsAndReportsTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase10_analytics.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase10_test_secret_key'
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

            # 1. Seed Skills
            skills_data = [
                ('Python', 'Programming Languages'),
                ('SQL', 'Databases'),
                ('Machine Learning', 'AI & ML'),
                ('Pandas', 'Data Science'),
                ('React.js', 'Web Development'),
                ('Docker', 'Cloud Computing')
            ]
            cls.skills = {}
            for name, cat in skills_data:
                sk = Skill(name=name, category=cat)
                db.session.add(sk)
                db.session.flush()
                cls.skills[name] = sk

            # 2. Seed Student User
            student = User(
                full_name='Maya Lin',
                email='maya.lin@internai.edu',
                mobile='+91 9123456789',
                college='National Engineering College',
                degree='B.Tech',
                department='Computer Science & AI',
                semester='6th Semester',
                role='student'
            )
            student.set_password('mayapass123')
            db.session.add(student)
            db.session.flush()
            cls.student_id = student.id

            profile = StudentProfile(
                user_id=student.id,
                university='National Engineering College',
                major='Computer Science & AI',
                graduation_year=2026,
                target_role='Machine Learning Engineer',
                cluster_name='AI & Data Analytics'
            )
            db.session.add(profile)

            # Verified Skills
            ss1 = StudentSkill(user_id=student.id, skill_id=cls.skills['Python'].id, proficiency='advanced')
            ss2 = StudentSkill(user_id=student.id, skill_id=cls.skills['Pandas'].id, proficiency='intermediate')
            ss3 = StudentSkill(user_id=student.id, skill_id=cls.skills['SQL'].id, proficiency='intermediate')
            db.session.add_all([ss1, ss2, ss3])

            # 3. Seed Admin User
            admin = User(
                full_name='System Director',
                email='director.admin@internai.edu',
                mobile='+91 9000000000',
                college='InternAI Operations',
                degree='Staff',
                department='Administration',
                semester='Staff',
                role='admin'
            )
            admin.set_password('directorpass123')
            db.session.add(admin)
            db.session.flush()
            cls.admin_id = admin.id

            # 4. Seed Internship
            intern = Internship(
                title='ML Research Intern',
                company='NeuroLab AI',
                location='Bangalore',
                domain='Machine Learning',
                internship_type='Remote',
                stipend='$1,400/mo',
                duration='6 Months',
                description='Train neural models with Python and Pandas.',
                is_active=True
            )
            db.session.add(intern)
            db.session.flush()
            cls.internship_id = intern.id

            link1 = InternshipSkill(internship_id=intern.id, skill_id=cls.skills['Python'].id, is_mandatory=True)
            link2 = InternshipSkill(internship_id=intern.id, skill_id=cls.skills['Machine Learning'].id, is_mandatory=True)
            link3 = InternshipSkill(internship_id=intern.id, skill_id=cls.skills['Docker'].id, is_mandatory=False)
            db.session.add_all([link1, link2, link3])

            # 5. Seed Recommendation Record
            rec = Recommendation(
                user_id=student.id,
                internship_id=intern.id,
                match_score=88.0,
                similarity_score=0.88,
                explanation='Strong Python competencies; recommend acquiring Machine Learning and Docker.'
            )
            db.session.add(rec)

            # 6. Seed Skill Gap Analysis
            gap = SkillGapAnalysis(
                user_id=student.id,
                internship_id=intern.id,
                coverage_percentage=66.7
            )
            gap.set_skills(
                existing_skills=['Python'],
                missing_skills=['Machine Learning', 'Docker'],
                missing_required=['Machine Learning'],
                missing_preferred=['Docker']
            )
            db.session.add(gap)

            # 7. Seed Learning Roadmap
            roadmap = LearningRoadmap(
                user_id=student.id,
                internship_id=intern.id,
                title='Machine Learning Readiness Roadmap',
                target_role='ML Research Intern',
                completion_percentage=50.0,
                total_modules=2,
                completed_modules=1,
                estimated_total_hours=40,
                estimated_remaining_hours=20
            )
            db.session.add(roadmap)
            db.session.flush()
            cls.roadmap_id = roadmap.id

            mod1 = RoadmapModule(
                roadmap_id=roadmap.id,
                skill_name='Machine Learning',
                topic_name='Foundations of Supervised Learning',
                module_order=1,
                estimated_duration_hours=20,
                status='Completed',
                practical_exercise='Train classification pipeline with Scikit-learn.'
            )
            mod2 = RoadmapModule(
                roadmap_id=roadmap.id,
                skill_name='Docker',
                topic_name='Model Containerization & Deployment',
                module_order=2,
                estimated_duration_hours=20,
                status='In Progress',
                practical_exercise='Containerize Flask inference API.'
            )
            db.session.add_all([mod1, mod2])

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

    def login_student(self):
        return self.client.post('/api/auth/login', json={
            'email': 'maya.lin@internai.edu',
            'password': 'mayapass123'
        })

    def login_admin(self):
        return self.client.post('/api/auth/login', json={
            'email': 'director.admin@internai.edu',
            'password': 'directorpass123'
        })

    def logout(self):
        return self.client.post('/api/auth/logout')

    # =========================================================================
    # 1. Student Analytics Endpoints
    # =========================================================================
    def test_01_student_overview(self):
        """Student overview returns real computed metrics."""
        self.login_student()
        res = self.client.get('/api/analytics/student/overview')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        ov = data['overview']
        self.assertEqual(ov['student_name'], 'Maya Lin')
        self.assertEqual(ov['total_recommendations'], 1)
        self.assertEqual(ov['total_skills_identified'], 3)
        self.assertGreaterEqual(ov['total_missing_skills'], 1)
        self.assertEqual(ov['completed_learning_modules'], 1)
        self.assertEqual(ov['roadmap_completion_percentage'], 50.0)

    def test_02_student_skills_analytics(self):
        """Student skills analytics returns proficiency and matched vs missing charts."""
        self.login_student()
        res = self.client.get('/api/analytics/student/skills')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIn('proficiency_chart', data)
        self.assertIn('matched_vs_missing_chart', data)
        self.assertIn('category_distribution_chart', data)

    def test_03_student_recommendations_analytics(self):
        """Student recommendations analytics returns match percentages and top matches."""
        self.login_student()
        res = self.client.get('/api/analytics/student/recommendations')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreaterEqual(len(data['recommendations']), 1)
        first_rec = data['recommendations'][0]
        self.assertEqual(first_rec['title'], 'ML Research Intern')
        self.assertEqual(first_rec['match_percentage'], 88.0)
        self.assertIn('Python', first_rec['matched_skills'])

    def test_04_student_roadmap_analytics(self):
        """Student roadmap analytics returns module breakdown and status chart."""
        self.login_student()
        res = self.client.get('/api/analytics/student/roadmap')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['total_roadmaps'], 1)
        rm = data['roadmaps'][0]
        self.assertEqual(rm['completion_percentage'], 50.0)
        self.assertEqual(len(rm['modules']), 2)

    # =========================================================================
    # 2. Admin Analytics Endpoints & Dynamic Temporal Filtering
    # =========================================================================
    def test_05_admin_overview_and_date_filtering(self):
        """Admin overview supports dynamic filtering by 7, 30, 90, and all days."""
        self.login_admin()

        for days in ['7', '30', '90', 'all']:
            res = self.client.get(f'/api/analytics/admin/overview?days={days}')
            self.assertEqual(res.status_code, 200)
            data = res.get_json()
            self.assertTrue(data['success'])
            self.assertEqual(data['filter_applied'], days)
            self.assertIn('summary', data)
            self.assertGreaterEqual(data['summary']['total_students'], 1)
            self.assertGreaterEqual(data['summary']['total_internships'], 1)

    def test_06_admin_trends_analytics(self):
        """Admin trends returns chronological activity and skill gap distributions."""
        self.login_admin()
        res = self.client.get('/api/analytics/admin/trends?days=30')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        trends = data['trends']
        self.assertIn('registration_trend_chart', trends)
        self.assertIn('recommendation_trend_chart', trends)
        self.assertIn('top_demanded_skills_chart', trends)
        self.assertIn('common_skill_gaps_chart', trends)

    # =========================================================================
    # 3. ReportLab PDF Generation
    # =========================================================================
    def test_07_download_student_performance_pdf(self):
        """Generates valid student performance PDF with '%PDF-' magic header."""
        self.login_student()
        res = self.client.get('/api/reports/student/performance/pdf')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, 'application/pdf')
        self.assertTrue(res.data.startswith(b'%PDF-'))
        self.assertIn('attachment', res.headers.get('Content-Disposition', ''))

    def test_08_download_recommendations_pdf(self):
        """Generates valid internship recommendations PDF."""
        self.login_student()
        res = self.client.get('/api/reports/student/recommendations/pdf')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, 'application/pdf')
        self.assertTrue(res.data.startswith(b'%PDF-'))

    def test_09_download_skill_gap_pdf(self):
        """Generates valid skill gap analysis PDF."""
        self.login_student()
        res = self.client.get(f'/api/reports/student/skill-gap/pdf?internship_id={self.internship_id}')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, 'application/pdf')
        self.assertTrue(res.data.startswith(b'%PDF-'))

    def test_10_download_roadmap_pdf(self):
        """Generates valid learning roadmap PDF."""
        self.login_student()
        res = self.client.get(f'/api/reports/student/roadmap/pdf?roadmap_id={self.roadmap_id}')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, 'application/pdf')
        self.assertTrue(res.data.startswith(b'%PDF-'))

    def test_11_download_admin_analytics_pdf(self):
        """Generates valid admin executive platform analytics PDF."""
        self.login_admin()
        res = self.client.get('/api/reports/admin/analytics/pdf?days=30')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, 'application/pdf')
        self.assertTrue(res.data.startswith(b'%PDF-'))

    # =========================================================================
    # 4. CSV Exports & Security Sanitization
    # =========================================================================
    def test_12_export_student_recommendations_csv(self):
        """Exports recommendations in CSV with correct headers."""
        self.login_student()
        res = self.client.get('/api/exports/student/recommendations/csv')
        self.assertEqual(res.status_code, 200)
        self.assertIn('text/csv', res.mimetype)
        content = res.data.decode('utf-8')
        self.assertIn('Rank,Internship Title,Company', content)
        self.assertIn('ML Research Intern', content)

    def test_13_export_student_skill_gap_csv(self):
        """Exports skill gap records in CSV."""
        self.login_student()
        res = self.client.get('/api/exports/student/skill-gap/csv')
        self.assertEqual(res.status_code, 200)
        content = res.data.decode('utf-8')
        self.assertIn('Analysis ID,Target Internship Title', content)
        self.assertIn('ML Research Intern', content)

    def test_14_export_student_roadmap_csv(self):
        """Exports roadmap modules in CSV."""
        self.login_student()
        res = self.client.get('/api/exports/student/roadmap/csv')
        self.assertEqual(res.status_code, 200)
        content = res.data.decode('utf-8')
        self.assertIn('Roadmap ID,Roadmap Title,Target Opportunity', content)
        self.assertIn('Foundations of Supervised Learning', content)

    def test_15_export_admin_students_csv_never_leaks_secrets(self):
        """Admin student export contains safe fields and strictly excludes password hashes."""
        self.login_admin()
        res = self.client.get('/api/exports/admin/students/csv')
        self.assertEqual(res.status_code, 200)
        content = res.data.decode('utf-8')
        self.assertIn('Student ID,Full Name,Email Address', content)
        self.assertIn('Maya Lin', content)

        # Critical security assertions:
        self.assertNotIn('password', content.lower())
        self.assertNotIn('pbkdf2', content.lower())
        self.assertNotIn('hash', content.lower())
        self.assertNotIn('secret', content.lower())

    def test_16_export_admin_internships_csv(self):
        """Admin internship export lists catalog details and skills."""
        self.login_admin()
        res = self.client.get('/api/exports/admin/internships/csv')
        self.assertEqual(res.status_code, 200)
        content = res.data.decode('utf-8')
        self.assertIn('Internship ID,Role Title,Company Name', content)
        self.assertIn('ML Research Intern', content)
        self.assertIn('Python', content)

    # =========================================================================
    # 5. Security & Role Authorization Enforcement
    # =========================================================================
    def test_17_unauthenticated_requests_blocked(self):
        """Unauthenticated requests return 401."""
        self.logout()
        res = self.client.get('/api/analytics/student/overview')
        self.assertEqual(res.status_code, 401)
        pdf_res = self.client.get('/api/reports/student/performance/pdf')
        self.assertEqual(pdf_res.status_code, 401)
        csv_res = self.client.get('/api/exports/student/recommendations/csv')
        self.assertEqual(csv_res.status_code, 401)

    def test_18_student_forbidden_from_admin_reports_and_analytics(self):
        """Student accounts cannot access administrative analytics, PDF reports, or exports."""
        self.login_student()
        # Admin analytics
        res = self.client.get('/api/analytics/admin/overview')
        self.assertEqual(res.status_code, 403)
        # Admin PDF
        pdf_res = self.client.get('/api/reports/admin/analytics/pdf')
        self.assertEqual(pdf_res.status_code, 403)
        # Admin CSV
        csv_res = self.client.get('/api/exports/admin/students/csv')
        self.assertEqual(csv_res.status_code, 403)


if __name__ == '__main__':
    unittest.main()
