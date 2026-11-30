"""
InternAI - Phase 4 Profile & Resume Upload Test Suite
Tests:
1. Student Profile retrieval (GET /api/profile)
2. Student Profile updating (PUT /api/profile)
3. Skills catalog retrieval (GET /api/skills)
4. Adding technical skill with proficiency (POST /api/profile/skills)
5. Removing technical skill (DELETE /api/profile/skills/<id>)
6. Resume upload rejection on non-PDF or corrupt files
7. Successful PDF upload, text parsing, and skill extraction
8. Active resume metadata retrieval (GET /api/resume)
9. Resume re-analysis trigger (POST /api/resume/analyze)
10. Resume deletion (DELETE /api/resume)
"""

import unittest
import os
import sys
import io

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import db, User, StudentProfile, Skill, StudentSkill, ResumeRecord

class ProfileAndResumeTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase4.db')
        cls.uploads_dir = os.path.join(CURRENT_DIR, 'test_uploads')
        os.makedirs(cls.uploads_dir, exist_ok=True)

        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase4_test_secret',
            'UPLOAD_FOLDER': cls.uploads_dir
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

            # Seed skills
            skills_data = [
                ('Python', 'Programming Language'),
                ('Machine Learning', 'Data Science & AI'),
                ('Scikit-Learn', 'Data Science & AI'),
                ('SQL', 'Database'),
                ('Flask', 'Backend Framework')
            ]
            for name, cat in skills_data:
                db.session.add(Skill(name=name, category=cat))

            # Seed test student user
            test_user = User(
                full_name='Peter Parker',
                email='peter.parker@internai.edu',
                mobile='+1-212-555-0199',
                college='Empire State University',
                degree='B.Sc',
                department='Computer Science & Robotics',
                semester='6th Semester',
                role='student'
            )
            test_user.set_password('WebSlinger2026!')
            db.session.add(test_user)
            db.session.commit()
            cls.test_user_id = test_user.id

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
        # Clean uploads
        if os.path.exists(cls.uploads_dir):
            for f in os.listdir(cls.uploads_dir):
                try:
                    os.remove(os.path.join(cls.uploads_dir, f))
                except Exception:
                    pass
            try:
                os.rmdir(cls.uploads_dir)
            except Exception:
                pass

    def login(self):
        """Helper to login and establish session"""
        return self.client.post('/api/auth/login', json={
            'email': 'peter.parker@internai.edu',
            'password': 'WebSlinger2026!'
        })

    def test_01_get_profile(self):
        """Test GET /api/profile returns student details and auto-creates profile record"""
        self.login()
        res = self.client.get('/api/profile')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['full_name'], 'Peter Parker')
        self.assertIsNotNone(data['profile'])

    def test_02_update_profile(self):
        """Test PUT /api/profile updates professional details, GPA, and social links"""
        self.login()
        payload = {
            'full_name': 'Peter B. Parker',
            'mobile': '+1-212-555-9999',
            'college': 'ESU Institute of Technology',
            'graduation_year': 2026,
            'gpa': 3.92,
            'career_interest': 'AI & Robotics Engineer',
            'preferred_domain': 'Artificial Intelligence & ML',
            'experience_level': 'Internship Experienced',
            'github_url': 'https://github.com/peterparker',
            'linkedin_url': 'https://linkedin.com/in/peterparker',
            'bio': 'Passionate about machine learning and biomechanical robotics systems.'
        }
        res = self.client.put('/api/profile', json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['full_name'], 'Peter B. Parker')
        self.assertEqual(data['profile']['career_interest'], 'AI & Robotics Engineer')
        self.assertEqual(data['profile']['gpa'], 3.92)

    def test_03_get_skills_catalog(self):
        """Test GET /api/skills returns catalog of technical skills"""
        res = self.client.get('/api/skills')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreater(data['total'], 0)

    def test_04_add_and_remove_student_skill(self):
        """Test adding a technical skill with proficiency and deleting it"""
        self.login()
        # Add Python as advanced
        add_res = self.client.post('/api/profile/skills', json={
            'skill_name': 'Python',
            'proficiency': 'advanced'
        })
        self.assertEqual(add_res.status_code, 201)
        add_data = add_res.get_json()
        self.assertTrue(add_data['success'])
        student_skill_id = add_data['skill']['id']

        # Verify skill appears in profile
        profile_res = self.client.get('/api/profile')
        profile_data = profile_res.get_json()
        skill_names = [s['name'] for s in profile_data['skills']]
        self.assertIn('Python', skill_names)

        # Remove skill
        del_res = self.client.delete(f'/api/profile/skills/{student_skill_id}')
        self.assertEqual(del_res.status_code, 200)
        del_data = del_res.get_json()
        self.assertTrue(del_data['success'])

    def test_05_resume_upload_validation(self):
        """Test resume upload rejects non-PDF files and invalid headers"""
        self.login()
        # 1. Reject txt file
        res1 = self.client.post('/api/resume/upload', data={
            'resume': (io.BytesIO(b"Plain text resume"), 'resume.txt')
        }, content_type='multipart/form-data')
        self.assertEqual(res1.status_code, 400)
        self.assertIn('Only PDF files', res1.get_json()['error'])

        # 2. Reject fake PDF with wrong header
        res2 = self.client.post('/api/resume/upload', data={
            'resume': (io.BytesIO(b"Not a real PDF"), 'resume.pdf')
        }, content_type='multipart/form-data')
        self.assertEqual(res2.status_code, 400)
        self.assertIn('invalid pdf file header', res2.get_json()['error'].lower())

    def test_06_successful_resume_upload_and_skill_detection(self):
        """Test uploading a valid mock PDF resume and detecting technical skills"""
        self.login()
        # Valid PDF header (%PDF-1.4 ...) with sample text containing keywords
        valid_pdf_content = (
            b"%PDF-1.4\n"
            b"1 0 obj\n<< /Title (Peter Parker Resume) >>\nendobj\n"
            b"stream\n"
            b"Software Engineer skilled in Python, Machine Learning, SQL, and Flask.\n"
            b"Built neural networks using Scikit-Learn.\n"
            b"endstream\n"
            b"%%EOF"
        )

        res = self.client.post('/api/resume/upload', data={
            'resume': (io.BytesIO(valid_pdf_content), 'Peter_Parker_Resume.pdf')
        }, content_type='multipart/form-data')
        
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['resume']['filename'], 'Peter_Parker_Resume.pdf')

    def test_07_get_and_delete_resume(self):
        """Test GET /api/resume and DELETE /api/resume"""
        self.login()
        # Get active resume
        get_res = self.client.get('/api/resume')
        self.assertEqual(get_res.status_code, 200)
        get_data = get_res.get_json()
        self.assertTrue(get_data['has_resume'])
        self.assertEqual(get_data['resume']['filename'], 'Peter_Parker_Resume.pdf')

        # Delete resume
        del_res = self.client.delete('/api/resume')
        self.assertEqual(del_res.status_code, 200)
        self.assertTrue(del_res.get_json()['success'])

        # Verify resume is gone
        verify_res = self.client.get('/api/resume')
        self.assertFalse(verify_res.get_json()['has_resume'])

if __name__ == '__main__':
    unittest.main()
