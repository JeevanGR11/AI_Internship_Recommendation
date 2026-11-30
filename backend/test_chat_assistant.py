"""
InternAI - Phase 11 AI Career Assistant Test Suite
Validates:
1. Context-Grounded Student Data Retrieval
2. Rule-Based Intent Classifier (Greetings, Internships, Skills Gap, Resume, Roadmaps, Interviews)
3. Multi-Tenant Chat Persistence:
   - POST /api/chat/conversations
   - GET /api/chat/conversations
   - POST /api/chat/message (persists user and assistant messages)
   - GET /api/chat/conversations/<id>
   - DELETE /api/chat/conversations/<id>
4. Strict Multi-Tenant Security (Cross-student access forbidden)
5. Zero-Hallucination & Grounded Response Accuracy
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
    SkillGapAnalysis, LearningRoadmap, RoadmapModule,
    ChatConversation, ChatMessage
)
from services import CareerAssistantService


class ChatAssistantTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase11_chat.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase11_test_secret_key'
        })
        cls.client = cls.app.test_client()
        cls.service = CareerAssistantService()

        with cls.app.app_context():
            db.create_all()

            # Seed Skills
            py = Skill(name='Python', category='Programming Languages')
            sql = Skill(name='SQL', category='Databases')
            docker = Skill(name='Docker', category='Cloud')
            ml = Skill(name='Machine Learning', category='AI')
            db.session.add_all([py, sql, docker, ml])
            db.session.flush()

            # Student 1 (Primary User)
            s1 = User(
                full_name='Elena Rostova',
                email='elena.rostova@internai.edu',
                mobile='+91 9111122222',
                college='Engineering Institute',
                degree='B.Tech',
                department='Computer Science',
                semester='6th Semester',
                role='student'
            )
            s1.set_password('elenapass123')
            db.session.add(s1)
            db.session.flush()
            cls.student1_id = s1.id

            prof1 = StudentProfile(
                user_id=s1.id,
                university='Engineering Institute',
                major='Computer Science',
                graduation_year=2026,
                target_role='Python & ML Intern',
                cluster_name='Machine Learning Specialist'
            )
            db.session.add(prof1)

            # Verified skills for Student 1
            ss1 = StudentSkill(user_id=s1.id, skill_id=py.id, proficiency='advanced')
            ss2 = StudentSkill(user_id=s1.id, skill_id=sql.id, proficiency='intermediate')
            db.session.add_all([ss1, ss2])

            # Student 2 (Cross-tenant security check)
            s2 = User(
                full_name='Kenji Sato',
                email='kenji.sato@internai.edu',
                mobile='+91 9333344444',
                college='Tech College',
                degree='B.Sc',
                department='Information Tech',
                semester='4th Semester',
                role='student'
            )
            s2.set_password('kenjipass123')
            db.session.add(s2)
            db.session.flush()
            cls.student2_id = s2.id

            # Seed Internship
            intern = Internship(
                title='Python Backend & AI Intern',
                company='Apex Digital',
                location='Remote',
                domain='Software Engineering',
                internship_type='Remote',
                stipend='$1,200/mo',
                duration='6 Months',
                description='Build backend microservices in Python.',
                is_active=True
            )
            db.session.add(intern)
            db.session.flush()
            cls.internship_id = intern.id

            link1 = InternshipSkill(internship_id=intern.id, skill_id=py.id, is_mandatory=True)
            link2 = InternshipSkill(internship_id=intern.id, skill_id=docker.id, is_mandatory=True)
            db.session.add_all([link1, link2])

            # Recommendation for Student 1
            rec = Recommendation(
                user_id=s1.id,
                internship_id=intern.id,
                match_score=85.0,
                similarity_score=0.85,
                explanation='Matches advanced Python skills; Docker required for production containerization.'
            )
            db.session.add(rec)

            # Skill Gap Analysis for Student 1
            gap = SkillGapAnalysis(
                user_id=s1.id,
                internship_id=intern.id,
                coverage_percentage=50.0
            )
            gap.set_skills(
                existing_skills=['Python'],
                missing_skills=['Docker'],
                missing_required=['Docker']
            )
            db.session.add(gap)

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

    def login_student1(self):
        return self.client.post('/api/auth/login', json={
            'email': 'elena.rostova@internai.edu',
            'password': 'elenapass123'
        })

    def login_student2(self):
        return self.client.post('/api/auth/login', json={
            'email': 'kenji.sato@internai.edu',
            'password': 'kenjipass123'
        })

    def logout(self):
        return self.client.post('/api/auth/logout')

    # =========================================================================
    # Test 1: Student Context Extraction
    # =========================================================================
    def test_01_student_context_grounding(self):
        """Verifies context extraction extracts verified skills and recommendations."""
        with self.app.app_context():
            ctx = self.service.get_student_context(self.student1_id)
            self.assertEqual(ctx['full_name'], 'Elena Rostova')
            self.assertIn('Python', ctx['verified_skill_names'])
            self.assertIn('SQL', ctx['verified_skill_names'])
            self.assertGreaterEqual(len(ctx['recommendations']), 1)
            self.assertEqual(ctx['recommendations'][0]['company'], 'Apex Digital')
            self.assertIsNotNone(ctx['latest_skill_gap'])
            self.assertIn('Docker', ctx['latest_skill_gap']['missing_skills'])

    # =========================================================================
    # Test 2: Intent Classification
    # =========================================================================
    def test_02_intent_classification(self):
        """Validates intent classifier on typical student queries."""
        self.assertEqual(self.service.classify_intent("Hello there!"), 'greeting')
        self.assertEqual(self.service.classify_intent("Which internship suits my profile?"), 'internship_guidance')
        self.assertEqual(self.service.classify_intent("What skills am I missing for this role?"), 'skill_gap_guidance')
        self.assertEqual(self.service.classify_intent("How can I improve my resume?"), 'resume_improvement')
        self.assertEqual(self.service.classify_intent("What is my learning roadmap progress?"), 'roadmap_guidance')
        self.assertEqual(self.service.classify_intent("Prepare me for a technical interview"), 'interview_prep')
        self.assertEqual(self.service.classify_intent("What career options are best for me?"), 'career_path')
        self.assertEqual(self.service.classify_intent("How does Python list indexing work?"), 'technical_question')

    # =========================================================================
    # Test 3: Conversation Creation & Message Dispatching API
    # =========================================================================
    def test_03_create_conversation(self):
        """Student can explicitly create a new conversation thread."""
        self.login_student1()
        res = self.client.post('/api/chat/conversations', json={
            'title': 'Python Career Strategy Consultation'
        })
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data['success'])
        conv = data['conversation']
        self.assertEqual(conv['title'], 'Python Career Strategy Consultation')
        ChatAssistantTestCase.conv1_id = conv['id']

    def test_04_send_message_and_grounded_response(self):
        """Student sends a question; receives a context-grounded response and suggestions."""
        self.login_student1()
        res = self.client.post('/api/chat/message', json={
            'conversation_id': ChatAssistantTestCase.conv1_id,
            'message': 'Which internship suits my profile best?'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['conversation_id'], ChatAssistantTestCase.conv1_id)
        self.assertIn('message', data)
        assistant_content = data['message']['content']
        self.assertIn('Python', assistant_content)
        self.assertIn('Apex Digital', assistant_content)
        self.assertIsInstance(data['suggestions'], list)
        self.assertGreaterEqual(len(data['suggestions']), 1)

    def test_05_skill_gap_query(self):
        """Assistant accurately identifies missing skills without hallucination."""
        self.login_student1()
        res = self.client.post('/api/chat/message', json={
            'conversation_id': ChatAssistantTestCase.conv1_id,
            'message': 'What skills am I missing for the Apex Digital role?'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        content = data['message']['content']
        self.assertIn('Docker', content) # Grounded in DB gap analysis

    def test_06_interview_prep_query(self):
        """Assistant provides targeted technical and behavioral practice questions."""
        self.login_student1()
        res = self.client.post('/api/chat/message', json={
            'conversation_id': ChatAssistantTestCase.conv1_id,
            'message': 'Prepare me for an internship interview.'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        content = data['message']['content']
        self.assertIn('Question', content)
        self.assertIn('Python', content)

    def test_07_resume_improvement_query(self):
        """Assistant provides resume advice highlighting verified skills and truthfulness."""
        self.login_student1()
        res = self.client.post('/api/chat/message', json={
            'conversation_id': ChatAssistantTestCase.conv1_id,
            'message': 'How can I improve my resume?'
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        content = data['message']['content']
        self.assertIn('Resume', content)
        self.assertIn('Python', content)
        self.assertIn('Never fabricate', content)

    # =========================================================================
    # Test 4: Conversation History & Message Persistence
    # =========================================================================
    def test_08_get_conversation_messages(self):
        """Retrieves full message history of the conversation."""
        self.login_student1()
        res = self.client.get(f'/api/chat/conversations/{ChatAssistantTestCase.conv1_id}')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        conv = data['conversation']
        self.assertGreaterEqual(len(conv['messages']), 4)
        roles = [m['role'] for m in conv['messages']]
        self.assertIn('user', roles)
        self.assertIn('assistant', roles)

    def test_09_list_user_conversations(self):
        """Lists conversations belonging to the active student."""
        self.login_student1()
        res = self.client.get('/api/chat/conversations')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreaterEqual(len(data['conversations']), 1)

    # =========================================================================
    # Test 5: Multi-Tenant Security & Ownership Isolation
    # =========================================================================
    def test_10_cross_student_access_denied(self):
        """Kenji cannot view or delete Elena's conversation."""
        self.login_student2()

        # Attempt to read Elena's conversation
        res = self.client.get(f'/api/chat/conversations/{ChatAssistantTestCase.conv1_id}')
        self.assertEqual(res.status_code, 404)
        data = res.get_json()
        self.assertFalse(data['success'])
        self.assertIn('access denied', data['error'].lower())

        # Attempt to delete Elena's conversation
        del_res = self.client.delete(f'/api/chat/conversations/{ChatAssistantTestCase.conv1_id}')
        self.assertEqual(del_res.status_code, 404)

        # Attempt to post message into Elena's conversation
        post_res = self.client.post('/api/chat/message', json={
            'conversation_id': ChatAssistantTestCase.conv1_id,
            'message': 'Sneaky intrusion message'
        })
        self.assertEqual(post_res.status_code, 400)

    def test_11_unauthenticated_requests_blocked(self):
        """Unauthenticated requests return 401."""
        self.logout()
        res = self.client.get('/api/chat/conversations')
        self.assertEqual(res.status_code, 401)
        post_res = self.client.post('/api/chat/message', json={'message': 'hello'})
        self.assertEqual(post_res.status_code, 401)

    # =========================================================================
    # Test 6: Input Validation & Deletion
    # =========================================================================
    def test_12_empty_and_excessive_message_validation(self):
        """Validates empty strings and oversized messages are rejected."""
        self.login_student1()
        # Empty
        res1 = self.client.post('/api/chat/message', json={'message': '   '})
        self.assertEqual(res1.status_code, 400)
        # Oversized
        res2 = self.client.post('/api/chat/message', json={'message': 'A' * 3500})
        self.assertEqual(res2.status_code, 400)

    def test_13_delete_conversation(self):
        """Owner can delete their conversation."""
        self.login_student1()
        res = self.client.delete(f'/api/chat/conversations/{ChatAssistantTestCase.conv1_id}')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])

        # Verify 404 after deletion
        get_res = self.client.get(f'/api/chat/conversations/{ChatAssistantTestCase.conv1_id}')
        self.assertEqual(get_res.status_code, 404)


if __name__ == '__main__':
    unittest.main()
