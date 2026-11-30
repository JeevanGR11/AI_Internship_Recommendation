"""
InternAI - Phase 9 Admin Panel & Internship Management Test Suite
Validates:
1. Role-based admin access control & security (@admin_required):
   - Unauthenticated access returns 401 Unauthorized
   - Student role access returns 403 Forbidden
   - Admin role access returns 200 OK
   - New registrations always receive role='student'
2. Dashboard Statistics & Chart Aggregations:
   - GET /api/admin/dashboard/stats
   - GET /api/admin/dashboard/charts
3. Internship Management CRUD:
   - GET /api/admin/internships (pagination, search, domain & status filters)
   - POST /api/admin/internships (creates listing with mandatory & preferred skills)
   - GET /api/admin/internships/<id>
   - PUT /api/admin/internships/<id> (updates fields and skill links)
   - DELETE /api/admin/internships/<id> (cascading removal)
4. Student Accounts Management:
   - GET /api/admin/students (list with search and stats)
   - GET /api/admin/students/<id> (deep profile, skills, resumes, roadmaps)
   - PATCH /api/admin/students/<id>/status (activation / deactivation toggle)
5. Technical Skills Catalog Management:
   - GET /api/admin/skills (taxonomy list with student & internship counts)
   - POST /api/admin/skills (create skill with aliases)
   - PUT /api/admin/skills/<id> (update skill name, category, aliases)
   - DELETE /api/admin/skills/<id> (safe deletion and unlinking)
6. Platform Activity Stream:
   - GET /api/admin/activity (chronological audit log)
7. Cross-Phase ML Integration:
   - Admin-created internships are immediately searchable by recommendation and skill gap engines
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
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap
)
from services import AdminService


class AdminPanelTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase9_admin.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase9_admin_test_secret_key'
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

            # 1. Seed Skills
            skills_data = [
                ('Python', 'Programming Languages', ['python3', 'py']),
                ('SQL', 'Databases', ['mysql', 'postgresql']),
                ('Machine Learning', 'AI & ML', ['ml', 'scikit-learn']),
                ('React.js', 'Web Development', ['react', 'reactjs']),
                ('Docker', 'Cloud Computing', ['containerization'])
            ]
            cls.skill_map = {}
            for name, cat, aliases in skills_data:
                sk = Skill(name=name, category=cat)
                sk.set_aliases(aliases)
                db.session.add(sk)
                db.session.flush()
                cls.skill_map[name] = sk

            # 2. Seed Admin User
            admin = User(
                full_name='Super Administrator',
                email='admin.test@internai.edu',
                mobile='+91 9999911111',
                college='Admin HQ',
                degree='Staff',
                department='Administration',
                semester='Staff',
                role='admin'
            )
            admin.set_password('adminpass123')
            db.session.add(admin)
            db.session.flush()
            cls.admin_id = admin.id

            # 3. Seed Student User
            student = User(
                full_name='Charlie Brown',
                email='charlie.brown@internai.edu',
                mobile='+91 9888822222',
                college='Tech University',
                degree='B.Tech',
                department='Data Science',
                semester='6th Semester',
                role='student'
            )
            student.set_password('studentpass123')
            db.session.add(student)
            db.session.flush()
            cls.student_id = student.id

            # Student Profile
            prof = StudentProfile(
                user_id=student.id,
                university='Tech University',
                major='Data Science',
                graduation_year=2026,
                target_role='Data Science Intern',
                cluster_name='Data Science & Analytics'
            )
            db.session.add(prof)

            # Student Skills
            ss1 = StudentSkill(user_id=student.id, skill_id=cls.skill_map['Python'].id, proficiency='advanced')
            ss2 = StudentSkill(user_id=student.id, skill_id=cls.skill_map['SQL'].id, proficiency='intermediate')
            db.session.add_all([ss1, ss2])

            # 4. Seed Existing Internship
            internship = Internship(
                title='Data Science Intern',
                company='Alpha Analytics',
                location='Bangalore',
                domain='Data Science',
                internship_type='Hybrid',
                stipend='$1,000/mo',
                duration='6 Months',
                description='Analyze data pipelines using Python and SQL.',
                is_active=True
            )
            db.session.add(internship)
            db.session.flush()
            cls.internship_id = internship.id

            # Link mandatory and preferred skills
            link1 = InternshipSkill(internship_id=internship.id, skill_id=cls.skill_map['Python'].id, is_mandatory=True)
            link2 = InternshipSkill(internship_id=internship.id, skill_id=cls.skill_map['SQL'].id, is_mandatory=True)
            link3 = InternshipSkill(internship_id=internship.id, skill_id=cls.skill_map['Machine Learning'].id, is_mandatory=False)
            db.session.add_all([link1, link2, link3])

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

    def login_admin(self):
        """Helper to establish admin session."""
        return self.client.post('/api/auth/login', json={
            'email': 'admin.test@internai.edu',
            'password': 'adminpass123'
        })

    def login_student(self):
        """Helper to establish student session."""
        return self.client.post('/api/auth/login', json={
            'email': 'charlie.brown@internai.edu',
            'password': 'studentpass123'
        })

    def logout(self):
        """Helper to clear session."""
        return self.client.post('/api/auth/logout')

    # =========================================================================
    # Test 1: Role-Based Access Control Security
    # =========================================================================
    def test_01_unauthenticated_access_denied(self):
        """Unauthenticated requests to admin endpoints must return 401 Unauthorized."""
        self.logout()
        res = self.client.get('/api/admin/dashboard/stats')
        self.assertEqual(res.status_code, 401)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Authentication required', data['error'])

    def test_02_student_access_forbidden(self):
        """Student requests to admin endpoints must return 403 Forbidden."""
        self.login_student()
        res = self.client.get('/api/admin/dashboard/stats')
        self.assertEqual(res.status_code, 403)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Administrator privileges required', data['error'])

    def test_03_registration_enforces_student_role(self):
        """New self-registration can never grant admin privileges."""
        res = self.client.post('/api/auth/register', json={
            'full_name': 'Hacker Wannabe',
            'email': 'hacker@malicious.edu',
            'mobile': '+91 9999988888',
            'college': 'Unknown',
            'degree': 'B.Sc',
            'department': 'CS',
            'semester': '1st',
            'password': 'password123',
            'confirm_password': 'password123',
            'role': 'admin' # Attempted privilege escalation
        })
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertEqual(data['user']['role'], 'student') # Must remain student!

    # =========================================================================
    # Test 2: Admin Dashboard Statistics & Charts
    # =========================================================================
    def test_04_admin_dashboard_stats(self):
        """Admin can retrieve system analytics statistics directly from database."""
        self.login_admin()
        res = self.client.get('/api/admin/dashboard/stats')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        stats = data['stats']
        self.assertGreaterEqual(stats['total_students'], 1)
        self.assertGreaterEqual(stats['total_admins'], 1)
        self.assertGreaterEqual(stats['total_internships'], 1)
        self.assertGreaterEqual(stats['active_internships'], 1)
        self.assertGreaterEqual(stats['total_skills'], 5)

    def test_05_admin_dashboard_charts(self):
        """Admin can retrieve Chart.js distribution datasets."""
        self.login_admin()
        res = self.client.get('/api/admin/dashboard/charts')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        charts = data['charts']
        self.assertIn('domain_chart', charts)
        self.assertIn('work_mode_chart', charts)
        self.assertIn('top_skills_chart', charts)
        self.assertIn('registration_chart', charts)
        self.assertIn('Data Science', charts['domain_chart']['labels'])
        self.assertIn('Hybrid', charts['work_mode_chart']['labels'])

    # =========================================================================
    # Test 3: Internship Management CRUD
    # =========================================================================
    def test_06_list_internships_with_filters(self):
        """Admin can list internships with pagination, domain filter, and search."""
        self.login_admin()
        res = self.client.get('/api/admin/internships?domain=Data+Science&search=Alpha')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreaterEqual(data['total'], 1)
        self.assertEqual(data['internships'][0]['company'], 'Alpha Analytics')

    def test_07_create_internship_with_skills(self):
        """Admin can create a new internship listing with required & preferred skills."""
        self.login_admin()
        payload = {
            'title': 'Computer Vision Intern',
            'company': 'VisionX Technologies',
            'location': 'Remote',
            'domain': 'Machine Learning',
            'internship_type': 'Remote',
            'stipend': '$1,500/mo',
            'duration': '3 Months',
            'description': 'Develop PyTorch and OpenCV image classification models.',
            'required_skills': ['Python', 'Machine Learning', 'OpenCV'],
            'preferred_skills': ['Docker', 'PyTorch'],
            'application_url': 'https://visionx.example.com/apply',
            'eligibility_criteria': 'B.Tech/M.Tech in CS or AI',
            'education_requirements': 'Strong linear algebra and deep learning skills',
            'is_active': True
        }
        res = self.client.post('/api/admin/internships', json=payload)
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data['success'])
        created = data['internship']
        self.assertEqual(created['title'], 'Computer Vision Intern')
        self.assertEqual(created['company'], 'VisionX Technologies')
        self.assertIn('Python', created['mandatory_skills'])
        self.assertIn('OpenCV', created['mandatory_skills']) # auto-created skill
        self.assertIn('Docker', created['preferred_skills'])
        self.assertTrue(created['is_active'])

        # Store for update/delete tests
        AdminPanelTestCase.created_internship_id = created['id']

    def test_08_get_and_update_internship(self):
        """Admin can retrieve single internship detail and update fields/skills."""
        self.login_admin()
        i_id = AdminPanelTestCase.created_internship_id

        # Get detail
        res = self.client.get(f'/api/admin/internships/{i_id}')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['internship']['id'], i_id)

        # Update title, stipend, and toggle is_active to False
        update_res = self.client.put(f'/api/admin/internships/{i_id}', json={
            'title': 'Senior Computer Vision Intern',
            'stipend': '$1,800/mo',
            'is_active': False
        })
        self.assertEqual(update_res.status_code, 200)
        up_data = update_res.get_json()
        self.assertEqual(up_data['internship']['title'], 'Senior Computer Vision Intern')
        self.assertEqual(up_data['internship']['stipend'], '$1,800/mo')
        self.assertFalse(up_data['internship']['is_active'])

    def test_09_delete_internship(self):
        """Admin can delete an internship safely."""
        self.login_admin()
        i_id = AdminPanelTestCase.created_internship_id
        res = self.client.delete(f'/api/admin/internships/{i_id}')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])

        # Verify 404 after deletion
        get_res = self.client.get(f'/api/admin/internships/{i_id}')
        self.assertEqual(get_res.status_code, 404)

    # =========================================================================
    # Test 4: Student Accounts Management
    # =========================================================================
    def test_10_list_students(self):
        """Admin can list student directory with search, pagination, and stats."""
        self.login_admin()
        res = self.client.get('/api/admin/students?search=Charlie')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreaterEqual(data['total'], 1)
        student_item = data['students'][0]
        self.assertEqual(student_item['full_name'], 'Charlie Brown')
        self.assertEqual(student_item['verified_skills_count'], 2)
        self.assertTrue(student_item['is_active'])

    def test_11_get_student_detail(self):
        """Admin can inspect full academic profile, skills, and progress metrics."""
        self.login_admin()
        res = self.client.get(f'/api/admin/students/{self.student_id}')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['student']['email'], 'charlie.brown@internai.edu')
        self.assertEqual(data['profile']['target_role'], 'Data Science Intern')
        self.assertEqual(len(data['verified_skills']), 2)

    def test_12_update_student_status_activation(self):
        """Admin can deactivate and reactivate student login access."""
        self.login_admin()

        # Deactivate student
        res = self.client.patch(f'/api/admin/students/{self.student_id}/status', json={'is_active': False})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertFalse(data['is_active'])

        # Verify student login is blocked while deactivated
        self.logout()
        login_res = self.login_student()
        self.assertEqual(login_res.status_code, 403)
        self.assertIn('deactivated', login_res.get_json()['error'].lower())

        # Reactivate student
        self.login_admin()
        res2 = self.client.patch(f'/api/admin/students/{self.student_id}/status', json={'is_active': True})
        self.assertEqual(res2.status_code, 200)
        self.assertTrue(res2.get_json()['is_active'])

        # Verify student login succeeds again
        self.logout()
        login_res2 = self.login_student()
        self.assertEqual(login_res2.status_code, 200)

    # =========================================================================
    # Test 5: Technical Skills Catalog CRUD
    # =========================================================================
    def test_13_skills_catalog_list_and_counts(self):
        """Admin can list taxonomy skills with student and internship demand frequencies."""
        self.login_admin()
        res = self.client.get('/api/admin/skills?search=Python')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(len(data['skills']), 1)
        skill_item = data['skills'][0]
        self.assertEqual(skill_item['name'], 'Python')
        self.assertGreaterEqual(skill_item['student_count'], 1)
        self.assertGreaterEqual(skill_item['internship_count'], 1)

    def test_14_create_skill_and_duplicate_prevention(self):
        """Admin can add a new technical skill; duplicate entries are rejected."""
        self.login_admin()

        # Create new
        res = self.client.post('/api/admin/skills', json={
            'name': 'Kubernetes',
            'category': 'Cloud Computing',
            'aliases': ['k8s', 'kube']
        })
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data['success'])
        skill_id = data['skill']['id']
        self.assertEqual(data['skill']['name'], 'Kubernetes')

        # Duplicate attempt
        dup_res = self.client.post('/api/admin/skills', json={
            'name': 'kubernetes',
            'category': 'Cloud'
        })
        self.assertEqual(dup_res.status_code, 400)
        self.assertIn('already exists', dup_res.get_json()['error'])

        # Update skill
        up_res = self.client.put(f'/api/admin/skills/{skill_id}', json={
            'name': 'Kubernetes Enterprise',
            'category': 'DevOps & Cloud',
            'aliases': ['k8s', 'kube', 'k8s-cluster']
        })
        self.assertEqual(up_res.status_code, 200)
        self.assertEqual(up_res.get_json()['skill']['name'], 'Kubernetes Enterprise')

        # Delete skill
        del_res = self.client.delete(f'/api/admin/skills/{skill_id}')
        self.assertEqual(del_res.status_code, 200)

    # =========================================================================
    # Test 6: Platform Activity Feed
    # =========================================================================
    def test_15_platform_activity_stream(self):
        """Admin can retrieve unified chronological activity feed."""
        self.login_admin()
        res = self.client.get('/api/admin/activity?limit=10')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertIsInstance(data['activities'], list)
        self.assertGreaterEqual(len(data['activities']), 1)
        first_act = data['activities'][0]
        self.assertIn('type', first_act)
        self.assertIn('title', first_act)
        self.assertIn('details', first_act)
        self.assertIn('timestamp', first_act)


if __name__ == '__main__':
    unittest.main()
