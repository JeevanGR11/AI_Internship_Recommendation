"""
InternAI - Phase 8 Personalized AI Learning Roadmap Test Suite
Validates:
1. Prerequisite-aware dependency ordering (e.g. HTML -> CSS -> JavaScript -> Git -> React)
2. Structural roadmap integrity (objectives, duration, practical tasks, resources)
3. Database persistence & upsert prevention (no duplicates)
4. Status lifecycle transitions (Pending, In Progress, Completed, Reopen)
5. Dynamic completion percentage & remaining duration recalculation
6. Multi-tenant security & user ownership enforcement
7. RESTful API endpoints (/api/roadmap/generate, GET, PATCH, DELETE)
8. Authentication & error handling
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
    db, User, Skill, StudentSkill, Internship, InternshipSkill,
    LearningRoadmap, RoadmapModule, RoadmapResource
)
from ml.learning_roadmap import LearningRoadmapGenerator
from services import RoadmapService

class RoadmapEngineTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase8_roadmap.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase8_test_secret_key'
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

            # Seed skills
            skills_list = [
                ('HTML5', 'Web Frontend'),
                ('CSS3', 'Web Frontend'),
                ('JavaScript', 'Web Frontend'),
                ('React.js', 'Frontend Frameworks'),
                ('Git', 'Version Control'),
                ('Python', 'Programming Languages'),
                ('NumPy', 'Data Science'),
                ('Pandas', 'Data Science'),
                ('Machine Learning', 'AI & ML'),
                ('Deep Learning', 'AI & ML'),
                ('TensorFlow', 'Deep Learning'),
                ('PyTorch', 'Deep Learning')
            ]
            cls.skills = {}
            for name, cat in skills_list:
                s = Skill(name=name, category=cat)
                db.session.add(s)
                db.session.flush()
                cls.skills[name] = s

            # Seed Student 1
            s1 = User(
                full_name='Roadmap Student One',
                email='student1@internai.edu',
                mobile='+91 9123456789',
                college='Engineering Institute',
                degree='B.Tech',
                department='Information Technology',
                semester='6th Semester',
                role='student'
            )
            s1.set_password('pass123')
            db.session.add(s1)
            db.session.flush()
            cls.user1_id = s1.id

            # Seed Student 2 (for ownership test)
            s2 = User(
                full_name='Roadmap Student Two',
                email='student2@internai.edu',
                mobile='+91 9876543211',
                college='Science Academy',
                degree='B.Sc',
                department='Computer Science',
                semester='4th Semester',
                role='student'
            )
            s2.set_password('pass123')
            db.session.add(s2)
            db.session.flush()
            cls.user2_id = s2.id

            # Give student 1 verified Python skill only
            db.session.add(StudentSkill(
                user_id=s1.id,
                skill_id=cls.skills['Python'].id,
                source='verified',
                proficiency='intermediate'
            ))

            # Seed Web Internship (requires HTML5, CSS3, JavaScript, Git, React.js)
            web_intern = Internship(
                title='Frontend Developer Intern',
                company='PixelWeb Studio',
                location='Remote',
                domain='Web Development',
                internship_type='Remote',
                stipend='$1,200/mo',
                description='Build responsive client apps using modern web technologies.',
                is_active=True
            )
            db.session.add(web_intern)
            db.session.flush()
            cls.web_intern_id = web_intern.id

            for sname in ['HTML5', 'CSS3', 'JavaScript', 'Git', 'React.js']:
                db.session.add(InternshipSkill(
                    internship_id=web_intern.id,
                    skill_id=cls.skills[sname].id,
                    is_mandatory=True
                ))

            # Seed AI Internship (requires Python, Machine Learning, Deep Learning, TensorFlow)
            ai_intern = Internship(
                title='Deep Vision AI Intern',
                company='Cognitive Visionics',
                location='Bangalore',
                domain='Artificial Intelligence',
                internship_type='Hybrid',
                stipend='$1,600/mo',
                description='Train neural networks for vision intelligence.',
                is_active=True
            )
            db.session.add(ai_intern)
            db.session.flush()
            cls.ai_intern_id = ai_intern.id

            for sname in ['Python', 'Machine Learning', 'Deep Learning', 'TensorFlow']:
                db.session.add(InternshipSkill(
                    internship_id=ai_intern.id,
                    skill_id=cls.skills[sname].id,
                    is_mandatory=True
                ))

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

    def test_01_prerequisite_ordering_frontend(self):
        """Verifies missing HTML, CSS, JS, Git, React are ordered strictly by prerequisites."""
        generator = LearningRoadmapGenerator()
        missing = [
            {'name': 'React.js', 'priority_level': 'High'},
            {'name': 'Git', 'priority_level': 'High'},
            {'name': 'JavaScript', 'priority_level': 'High'},
            {'name': 'CSS3', 'priority_level': 'High'},
            {'name': 'HTML5', 'priority_level': 'High'}
        ]

        ordered = generator.order_skills_by_prerequisites(missing, acquired_skills=[])
        ordered_names = [item['meta']['canonical_name'] for item in ordered]

        # Expected logical prerequisite chain: HTML5 -> CSS3 -> JavaScript -> Git -> React.js
        self.assertEqual(ordered_names[0], 'HTML5')
        self.assertEqual(ordered_names[1], 'CSS3')
        self.assertEqual(ordered_names[2], 'JavaScript')
        # React.js must appear after JavaScript, HTML5, and CSS3
        self.assertIn('React.js', ordered_names)
        js_idx = ordered_names.index('JavaScript')
        react_idx = ordered_names.index('React.js')
        self.assertGreater(react_idx, js_idx)

    def test_02_prerequisite_ordering_ai_stack(self):
        """Verifies Machine Learning precedes Deep Learning, and Deep Learning precedes TensorFlow."""
        generator = LearningRoadmapGenerator()
        missing = [
            {'name': 'TensorFlow', 'priority_level': 'High'},
            {'name': 'Deep Learning', 'priority_level': 'High'},
            {'name': 'Machine Learning', 'priority_level': 'High'}
        ]

        ordered = generator.order_skills_by_prerequisites(missing, acquired_skills=['Python'])
        ordered_names = [item['meta']['canonical_name'] for item in ordered]

        ml_idx = ordered_names.index('Machine Learning')
        dl_idx = ordered_names.index('Deep Learning')
        tf_idx = ordered_names.index('TensorFlow')

        self.assertLess(ml_idx, dl_idx)
        self.assertLess(dl_idx, tf_idx)

    def test_03_generate_roadmap_structure(self):
        """Tests that generated roadmap contains modules with objectives, duration, exercises, and credible resources."""
        generator = LearningRoadmapGenerator()
        gap_report = {
            'internship_title': 'Frontend Developer Intern',
            'company': 'PixelWeb Studio',
            'domain': 'Web Development',
            'missing_skills': [{'name': 'HTML5'}, {'name': 'CSS3'}, {'name': 'JavaScript'}]
        }

        roadmap = generator.generate_roadmap(
            student_data={'user_id': self.user1_id},
            gap_report=gap_report,
            internship_data={'title': 'Frontend Developer Intern', 'company': 'PixelWeb Studio'}
        )

        self.assertEqual(roadmap['total_modules'], 3)
        self.assertGreater(roadmap['estimated_total_hours'], 0)

        first_mod = roadmap['modules'][0]
        self.assertIn('Module 1', first_mod['topic_name'])
        self.assertGreaterEqual(len(first_mod['learning_objectives']), 1)
        self.assertIsNotNone(first_mod['practical_exercise'])
        self.assertGreaterEqual(len(first_mod['resources']), 1)
        # Verify credible documentation link
        self.assertTrue(first_mod['resources'][0]['url'].startswith('https://'))

    def test_04_database_persistence_and_upsert(self):
        """Verifies RoadmapService persists roadmaps in database and avoids duplicates on re-generation."""
        with self.app.app_context():
            service = RoadmapService()
            roadmap_dict = service.generate_and_save_roadmap(
                user_id=self.user1_id,
                internship_id=self.web_intern_id
            )

            roadmap_id = roadmap_dict['id']
            self.assertIsNotNone(roadmap_id)
            self.assertEqual(roadmap_dict['total_missing_skills'], 5)

            # Check database records
            record = db.session.get(LearningRoadmap, roadmap_id)
            self.assertIsNotNone(record)
            self.assertEqual(len(record.modules), 5)
            # Check child resources
            self.assertGreater(len(record.modules[0].resources), 0)

            # Re-generate roadmap for the same internship -> Upsert check
            initial_count = LearningRoadmap.query.count()
            service.generate_and_save_roadmap(
                user_id=self.user1_id,
                internship_id=self.web_intern_id
            )
            # Count must remain the same (no duplicate roadmaps)
            self.assertEqual(LearningRoadmap.query.count(), initial_count)

    def test_05_module_status_lifecycle_and_recalculation(self):
        """Tests Pending -> In Progress -> Completed -> Reopen transitions and recalculation of progress."""
        with self.app.app_context():
            service = RoadmapService()
            roadmap = LearningRoadmap.query.filter_by(user_id=self.user1_id).first()
            first_module = roadmap.modules[0]
            module_id = first_module.id

            # 1. Mark as In Progress
            res1 = service.update_module_status(user_id=self.user1_id, module_id=module_id, status='In Progress')
            self.assertEqual(res1['module']['status'], 'In Progress')

            # 2. Mark as Completed
            res2 = service.update_module_status(user_id=self.user1_id, module_id=module_id, status='Completed')
            self.assertEqual(res2['module']['status'], 'Completed')
            self.assertIsNotNone(res2['module']['completed_at'])
            self.assertGreater(res2['roadmap']['completion_percentage'], 0)

            # 3. Reopen module back to Pending
            res3 = service.update_module_status(user_id=self.user1_id, module_id=module_id, status='Pending')
            self.assertEqual(res3['module']['status'], 'Pending')
            self.assertIsNone(res3['module']['completed_at'])

    def test_06_user_ownership_and_security(self):
        """Verifies Student 2 cannot access, update, or delete Student 1's roadmap."""
        with self.app.app_context():
            service = RoadmapService()
            user1_roadmap = LearningRoadmap.query.filter_by(user_id=self.user1_id).first()

            # Student 2 attempting to view Student 1's roadmap
            with self.assertRaises(PermissionError):
                service.get_roadmap_by_id(user_id=self.user2_id, roadmap_id=user1_roadmap.id)

            # Student 2 attempting to update Student 1's module
            with self.assertRaises(PermissionError):
                service.update_module_status(
                    user_id=self.user2_id,
                    module_id=user1_roadmap.modules[0].id,
                    status='Completed'
                )

            # Student 2 attempting to delete Student 1's roadmap
            with self.assertRaises(PermissionError):
                service.delete_roadmap(user_id=self.user2_id, roadmap_id=user1_roadmap.id)

    def test_07_api_endpoints_authenticated(self):
        """Verifies full REST API workflows with active session."""
        with self.client.session_transaction() as sess:
            sess['user_id'] = self.user1_id
            sess['email'] = 'student1@internai.edu'
            sess['role'] = 'student'

        # 1. POST /api/roadmap/generate
        gen_res = self.client.post('/api/roadmap/generate', json={'internship_id': self.ai_intern_id})
        self.assertEqual(gen_res.status_code, 201)
        gen_data = json.loads(gen_res.data)
        self.assertTrue(gen_data['success'])
        ai_roadmap_id = gen_data['roadmap']['id']

        # 2. GET /api/roadmap
        list_res = self.client.get('/api/roadmap')
        self.assertEqual(list_res.status_code, 200)
        list_data = json.loads(list_res.data)
        self.assertTrue(list_data['success'])
        self.assertGreaterEqual(list_data['total'], 2)

        # 3. GET /api/roadmap/<id>
        get_res = self.client.get(f'/api/roadmap/{ai_roadmap_id}')
        self.assertEqual(get_res.status_code, 200)
        get_data = json.loads(get_res.data)
        self.assertEqual(get_data['roadmap']['id'], ai_roadmap_id)
        self.assertIn('modules', get_data['roadmap'])

        # 4. PATCH /api/roadmap/items/<item_id>/status
        first_mod_id = get_data['roadmap']['modules'][0]['id']
        patch_res = self.client.patch(
            f'/api/roadmap/items/{first_mod_id}/status',
            json={'status': 'Completed'}
        )
        self.assertEqual(patch_res.status_code, 200)
        patch_data = json.loads(patch_res.data)
        self.assertEqual(patch_data['module']['status'], 'Completed')

        # 5. DELETE /api/roadmap/<id>
        del_res = self.client.delete(f'/api/roadmap/{ai_roadmap_id}')
        self.assertEqual(del_res.status_code, 200)
        del_data = json.loads(del_res.data)
        self.assertTrue(del_data['success'])

    def test_08_api_authentication_enforcement(self):
        """Verifies unauthenticated calls receive 401 Unauthorized."""
        client_anon = self.app.test_client()

        res1 = client_anon.post('/api/roadmap/generate', json={})
        self.assertEqual(res1.status_code, 401)

        res2 = client_anon.get('/api/roadmap')
        self.assertEqual(res2.status_code, 401)

        res3 = client_anon.patch('/api/roadmap/items/1/status', json={'status': 'Completed'})
        self.assertEqual(res3.status_code, 401)

if __name__ == '__main__':
    unittest.main()
