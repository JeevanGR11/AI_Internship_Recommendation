"""
InternAI - Phase 7 Advanced Machine Learning Skill Gap Analysis Test Suite
Validates:
1. Complete skill matching (100% match)
2. Partial skill matching
3. No matching skills (0% match)
4. No missing skills (zero gaps)
5. Internship with no required skills (Not Available / zero division protection)
6. Preferred skill comparison (separate mandatory vs preferred coverage)
7. Different student profiles (ML specialist vs Web developer)
8. Different internship requirements (AI role vs Web role)
9. Correct percentage calculation
10. Authentication and ownership checks
11. REST API endpoints:
    - GET /api/skill-gap/overview
    - GET /api/skill-gap/internship/{internship_id}
    - POST /api/skill-gap/analyze
    - GET /api/skill-gap/history
    - GET /api/skill-gap/priority-skills
    - GET /api/skill-gap/report/{internship_id}
"""

import unittest
import os
import sys
import json

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import (
    db, User, StudentProfile, Skill, StudentSkill, 
    Internship, InternshipSkill, SkillGapAnalysis, Recommendation
)
from ml.skill_gap_analyzer import (
    SkillGapAnalyzer,
    get_student_skills,
    get_internship_required_skills,
    get_internship_preferred_skills,
    compare_skills,
    calculate_skill_coverage,
    calculate_skill_priority,
    generate_gap_report
)
from services import SkillGapService

class SkillGapTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase7_skillgap.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase7_test_secret_key'
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

            # Seed skills
            skills_data = [
                ('Python', 'Programming Languages'),
                ('Machine Learning', 'Machine Learning'),
                ('Scikit-Learn', 'Machine Learning'),
                ('TensorFlow', 'Deep Learning'),
                ('PyTorch', 'Deep Learning'),
                ('SQL', 'Databases'),
                ('Docker', 'DevOps & Cloud'),
                ('Kubernetes', 'DevOps & Cloud'),
                ('HTML5', 'Web Frontend'),
                ('CSS3', 'Web Frontend'),
                ('JavaScript', 'Web Frontend'),
                ('React.js', 'Web Frontend')
            ]
            cls.skill_records = {}
            for name, cat in skills_data:
                s = Skill(name=name, category=cat)
                db.session.add(s)
                db.session.flush()
                cls.skill_records[name] = s

            # Seed Student 1: ML profile (Python, Machine Learning, Scikit-Learn)
            s1 = User(
                full_name='ML Student',
                email='ml.student@internai.edu',
                mobile='+91 9988776655',
                college='Tech University',
                degree='B.Tech',
                department='Computer Science & AI',
                semester='6th Semester',
                role='student'
            )
            s1.set_password('password123')
            db.session.add(s1)
            db.session.flush()
            cls.user1_id = s1.id

            for sname, prof in [('Python', 'advanced'), ('Machine Learning', 'intermediate'), ('Scikit-Learn', 'intermediate')]:
                db.session.add(StudentSkill(
                    user_id=s1.id,
                    skill_id=cls.skill_records[sname].id,
                    source='verified',
                    proficiency=prof
                ))

            # Seed Student 2: Web profile (HTML5, CSS3, JavaScript)
            s2 = User(
                full_name='Web Student',
                email='web.student@internai.edu',
                mobile='+91 9988776644',
                college='Design School',
                degree='BCA',
                department='Web Technologies',
                semester='4th Semester',
                role='student'
            )
            s2.set_password('password123')
            db.session.add(s2)
            db.session.flush()
            cls.user2_id = s2.id

            for sname in ['HTML5', 'CSS3', 'JavaScript']:
                db.session.add(StudentSkill(
                    user_id=s2.id,
                    skill_id=cls.skill_records[sname].id,
                    source='verified',
                    proficiency='advanced'
                ))

            # Seed Internship 1: AI role (requires Python, Machine Learning, TensorFlow; preferred: PyTorch, Docker)
            i1 = Internship(
                title='AI & Machine Learning Intern',
                company='DeepVision Labs',
                location='Remote',
                domain='Machine Learning',
                internship_type='Remote',
                stipend='$1,500/month',
                description='Work on ML models.',
                is_active=True
            )
            db.session.add(i1)
            db.session.flush()
            cls.ai_intern_id = i1.id

            for m_name in ['Python', 'Machine Learning', 'TensorFlow']:
                db.session.add(InternshipSkill(
                    internship_id=i1.id,
                    skill_id=cls.skill_records[m_name].id,
                    is_mandatory=True
                ))

            for p_name in ['PyTorch', 'Docker']:
                db.session.add(InternshipSkill(
                    internship_id=i1.id,
                    skill_id=cls.skill_records[p_name].id,
                    is_mandatory=False
                ))

            # Seed Internship 2: Web role (requires HTML5, CSS3, JavaScript, React.js)
            i2 = Internship(
                title='Frontend Developer Intern',
                company='PixelCraft Studio',
                location='Bangalore',
                domain='Web Development',
                internship_type='Hybrid',
                stipend='$1,200/month',
                description='Build frontend UI.',
                is_active=True
            )
            db.session.add(i2)
            db.session.flush()
            cls.web_intern_id = i2.id

            for m_name in ['HTML5', 'CSS3', 'JavaScript', 'React.js']:
                db.session.add(InternshipSkill(
                    internship_id=i2.id,
                    skill_id=cls.skill_records[m_name].id,
                    is_mandatory=True
                ))

            # Seed Internship 3: Zero required skills (division by zero protection)
            i3 = Internship(
                title='Open Project Explorer',
                company='Innovation Lab',
                location='Remote',
                domain='General Tech',
                internship_type='Remote',
                stipend='Unpaid',
                description='Open role without hard prerequisites.',
                is_active=True
            )
            db.session.add(i3)
            db.session.flush()
            cls.zero_intern_id = i3.id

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

    def test_01_division_by_zero_protection(self):
        """Scenario 5: Internship with no required skills returns Not Available / 0.0% without ZeroDivisionError."""
        analyzer = SkillGapAnalyzer()

        zero_cov = analyzer.calculate_skill_coverage(0, 0)
        self.assertFalse(zero_cov['is_available'])
        self.assertEqual(zero_cov['display'], 'Not Available')
        self.assertEqual(zero_cov['percentage'], 0.0)

        # Zero matched
        cov_zero = analyzer.calculate_skill_coverage(0, 4)
        self.assertTrue(cov_zero['is_available'])
        self.assertEqual(cov_zero['percentage'], 0.0)
        self.assertEqual(cov_zero['display'], '0.0%')

    def test_02_complete_skill_matching_and_no_missing_skills(self):
        """Scenarios 1 & 4: 100% complete match and 0 missing skills."""
        analyzer = SkillGapAnalyzer()
        student = {'skills': ['Python', 'Machine Learning', 'TensorFlow']}
        internship = {'title': 'AI Role', 'required_skills': ['Python', 'Machine Learning', 'TensorFlow']}

        rep = analyzer.generate_gap_report(student, internship)
        self.assertEqual(rep['readiness_status'], 'Ready')
        self.assertEqual(rep['readiness_percentage'], 100.0)
        self.assertEqual(rep['missing_skills_count'], 0)
        self.assertEqual(len(rep['matched_skills']), 3)

    def test_03_partial_skill_matching_and_percentage(self):
        """Scenarios 2 & 9: Partial matching (2/3 = 66.7%)."""
        analyzer = SkillGapAnalyzer()
        student = {'skills': ['Python', 'Machine Learning']}
        internship = {'title': 'AI Role', 'required_skills': ['Python', 'Machine Learning', 'TensorFlow']}

        rep = analyzer.generate_gap_report(student, internship)
        self.assertEqual(rep['readiness_percentage'], 66.7)
        self.assertEqual(rep['readiness_status'], 'Needs Preparation')
        self.assertEqual(len(rep['matched_skills']), 2)
        self.assertEqual(len(rep['missing_required']), 1)
        self.assertEqual(rep['missing_required'][0]['name'], 'TensorFlow')

    def test_04_no_matching_skills(self):
        """Scenario 3: Zero matching skills (0.0%)."""
        analyzer = SkillGapAnalyzer()
        student = {'skills': ['HTML5', 'CSS3']}
        internship = {'title': 'AI Role', 'required_skills': ['Python', 'TensorFlow']}

        rep = analyzer.generate_gap_report(student, internship)
        self.assertEqual(rep['readiness_percentage'], 0.0)
        self.assertEqual(rep['readiness_status'], 'Significant Gap')
        self.assertEqual(len(rep['matched_skills']), 0)
        self.assertEqual(len(rep['missing_required']), 2)

    def test_05_preferred_skill_comparison(self):
        """Scenario 6: Preferred skills coverage calculated separately from mandatory coverage."""
        analyzer = SkillGapAnalyzer()
        student = {'skills': ['Python', 'Docker']}
        internship = {
            'title': 'Backend Role',
            'required_skills': ['Python', 'SQL'],        # 1/2 matched = 50%
            'preferred_skills': ['Docker', 'Kubernetes'] # 1/2 matched = 50%
        }

        rep = analyzer.generate_gap_report(student, internship)
        self.assertEqual(rep['required_coverage']['percentage'], 50.0)
        self.assertEqual(rep['preferred_coverage']['percentage'], 50.0)
        self.assertEqual(len(rep['matched_required']), 1)
        self.assertEqual(len(rep['matched_preferred']), 1)
        self.assertEqual(len(rep['missing_required']), 1)
        self.assertEqual(len(rep['missing_preferred']), 1)

    def test_06_profile_divergence_and_internship_requirements(self):
        """Scenarios 7 & 8: ML profile vs Web profile against different internship requirements."""
        with self.app.app_context():
            service = SkillGapService()

            # ML Student vs AI Internship -> Strong match
            ml_rep = service.analyze_skill_gap(user_id=self.user1_id, internship_id=self.ai_intern_id)
            self.assertEqual(ml_rep['readiness_percentage'], 66.7) # Has Python, ML; missing TensorFlow

            # ML Student vs Web Internship -> Low match
            ml_web_rep = service.analyze_skill_gap(user_id=self.user1_id, internship_id=self.web_intern_id)
            self.assertEqual(ml_web_rep['readiness_percentage'], 0.0)

            # Web Student vs Web Internship -> High match (3/4 = 75%)
            web_rep = service.analyze_skill_gap(user_id=self.user2_id, internship_id=self.web_intern_id)
            self.assertEqual(web_rep['readiness_percentage'], 75.0) # Has HTML5, CSS3, JS; missing React.js

    def test_07_priority_engine_with_explanations(self):
        """Verifies missing skills priority ranking with frequency and explanation."""
        priorities = calculate_skill_priority(
            missing_required=[{'name': 'TensorFlow', 'category': 'Deep Learning'}],
            missing_preferred=[{'name': 'PyTorch', 'category': 'Deep Learning'}],
            skill_frequencies={'tensorflow': 4, 'pytorch': 2}
        )

        self.assertEqual(len(priorities), 2)
        # TensorFlow must be High priority with explanation
        self.assertEqual(priorities[0]['name'], 'TensorFlow')
        self.assertEqual(priorities[0]['priority_level'], 'High')
        self.assertIn('Mandatory requirement', priorities[0]['explanation'])
        self.assertIn('4 active', priorities[0]['explanation'])

    def test_08_api_endpoints_section8(self):
        """Validates all Section 8 REST API endpoints."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user1_id
            sess['email'] = 'ml.student@internai.edu'
            sess['role'] = 'student'

        # 1. GET /api/skill-gap/overview
        res1 = self.client.get('/api/skill-gap/overview')
        self.assertEqual(res1.status_code, 200)
        d1 = json.loads(res1.data)
        self.assertTrue(d1['success'])
        self.assertIn('total_required_skills', d1['overview'])
        self.assertIn('matched_skills_count', d1['overview'])
        self.assertIn('missing_skills_count', d1['overview'])

        # 2. GET /api/skill-gap/internship/{id}
        res2 = self.client.get(f'/api/skill-gap/internship/{self.ai_intern_id}')
        self.assertEqual(res2.status_code, 200)
        d2 = json.loads(res2.data)
        self.assertTrue(d2['success'])
        self.assertEqual(d2['report']['internship_id'], self.ai_intern_id)

        # 3. POST /api/skill-gap/analyze
        res3 = self.client.post('/api/skill-gap/analyze', json={'internship_id': self.ai_intern_id})
        self.assertEqual(res3.status_code, 200)
        d3 = json.loads(res3.data)
        self.assertTrue(d3['success'])
        self.assertIn('report', d3)

        # 4. GET /api/skill-gap/history
        res4 = self.client.get('/api/skill-gap/history')
        self.assertEqual(res4.status_code, 200)
        d4 = json.loads(res4.data)
        self.assertTrue(d4['success'])
        self.assertGreaterEqual(d4['total'], 1)

        # 5. GET /api/skill-gap/priority-skills
        res5 = self.client.get('/api/skill-gap/priority-skills')
        self.assertEqual(res5.status_code, 200)
        d5 = json.loads(res5.data)
        self.assertTrue(d5['success'])
        self.assertIn('priority_skills', d5)

        # 6. GET /api/skill-gap/report/{id} (Printable report)
        res6 = self.client.get(f'/api/skill-gap/report/{self.ai_intern_id}')
        self.assertEqual(res6.status_code, 200)
        d6 = json.loads(res6.data)
        self.assertTrue(d6['success'])
        self.assertIn('report_data', d6)
        self.assertEqual(d6['report_data']['student_name'], 'ML Student')

    def test_09_api_authentication_enforcement(self):
        """Scenario 10: Unauthenticated requests return 401."""
        anon_client = self.app.test_client()

        res1 = anon_client.get('/api/skill-gap/overview')
        self.assertEqual(res1.status_code, 401)

        res2 = anon_client.post('/api/skill-gap/analyze', json={'internship_id': self.ai_intern_id})
        self.assertEqual(res2.status_code, 401)

        res3 = anon_client.get(f'/api/skill-gap/report/{self.ai_intern_id}')
        self.assertEqual(res3.status_code, 401)

if __name__ == '__main__':
    unittest.main()
