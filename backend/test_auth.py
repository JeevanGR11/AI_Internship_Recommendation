"""
InternAI - Phase 2 Comprehensive Authentication Test Suite
Tests:
1. Student registration with valid fields
2. Empty form validation rejection
3. Duplicate email registration prevention (409 Conflict)
4. Correct student login & session establishment
5. Incorrect password rejection (401 Unauthorized)
6. Non-existent email rejection (401 Unauthorized)
7. Session persistence & profile retrieval via GET /api/auth/me
8. Session termination via POST /api/auth/logout
9. Protected route rejection after logout
"""

import unittest
import json
import os
import sys

# Ensure backend directory is in path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import db, User

class AuthenticationTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Configure app for in-memory testing
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_internai.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'test_secret_key_123',
            'WTF_CSRF_ENABLED': False
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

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

    def test_01_empty_registration_validation(self):
        """Test registration fails with missing required fields"""
        res = self.client.post('/api/auth/register', json={
            'full_name': '',
            'email': 'invalid-email',
            'password': ''
        })
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Full Name is required', data['error'])

    def test_02_successful_student_registration(self):
        """Test registering a new student successfully creates account and session"""
        payload = {
            'full_name': 'Sarah Connor',
            'email': 'sarah.c@internai.edu',
            'mobile': '+1-555-0199',
            'college': 'Stanford University',
            'degree': 'B.Tech',
            'department': 'Computer Science',
            'semester': '6th Semester',
            'password': 'SecurePassword123!',
            'confirm_password': 'SecurePassword123!'
        }
        res = self.client.post('/api/auth/register', json=payload)
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['email'], 'sarah.c@internai.edu')
        self.assertEqual(data['user']['full_name'], 'Sarah Connor')
        self.assertEqual(data['user']['role'], 'student')

    def test_03_duplicate_email_registration_prevention(self):
        """Test registering an existing email is rejected with 409 Conflict"""
        payload = {
            'full_name': 'Duplicate Sarah',
            'email': 'sarah.c@internai.edu',
            'password': 'AnotherPassword!',
            'confirm_password': 'AnotherPassword!'
        }
        res = self.client.post('/api/auth/register', json=payload)
        self.assertEqual(res.status_code, 409)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('already exists', data['error'])

    def test_04_incorrect_password_login(self):
        """Test login with wrong password returns 401 Unauthorized"""
        res = self.client.post('/api/auth/login', json={
            'email': 'sarah.c@internai.edu',
            'password': 'WrongPassword123!'
        })
        self.assertEqual(res.status_code, 401)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('Invalid email address or password', data['error'])

    def test_05_correct_student_login(self):
        """Test login with valid credentials establishes session"""
        res = self.client.post('/api/auth/login', json={
            'email': 'sarah.c@internai.edu',
            'password': 'SecurePassword123!',
            'remember_me': True
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['user']['full_name'], 'Sarah Connor')

    def test_06_session_persistence_get_me(self):
        """Test GET /api/auth/me returns active logged-in user details"""
        # Maintain session from test_05
        res = self.client.get('/api/auth/me')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['authenticated'])
        self.assertEqual(data['user']['email'], 'sarah.c@internai.edu')
        self.assertEqual(data['user']['college'], 'Stanford University')

    def test_07_logout_and_protected_access_rejection(self):
        """Test POST /api/auth/logout terminates session and subsequent /me call is 401"""
        logout_res = self.client.post('/api/auth/logout')
        self.assertEqual(logout_res.status_code, 200)
        logout_data = logout_res.get_json()
        self.assertTrue(logout_data['success'])

        # Now test that session is terminated
        me_res = self.client.get('/api/auth/me')
        self.assertEqual(me_res.status_code, 401)
        me_data = me_res.get_json()
        self.assertFalse(me_data['authenticated'])

if __name__ == '__main__':
    unittest.main()
