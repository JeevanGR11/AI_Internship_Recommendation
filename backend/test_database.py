"""
InternAI - Phase 3 Database & ORM Model Test Suite
Validates:
1. Environment variable loading (.env)
2. All 11 relational tables creation and mapping
3. User & StudentProfile 1-to-1 relationship
4. Skill & StudentSkill association
5. Internship & InternshipSkill association
6. ResumeRecord JSON skill serialization
7. Recommendation scores & constraints
8. SkillGapAnalysis record persistence
9. LearningRoadmap & LearningProgress 1-to-N relationship
10. Relational cascading delete integrity
"""

import unittest
import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from config import Config
from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, ResumeRecord,
    Recommendation, SkillGapAnalysis, LearningRoadmap, LearningProgress
)

class DatabaseModelsTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_database_phase3.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'test_db_secret'
        })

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

    def test_01_env_configuration_loaded(self):
        """Verify environment variables are properly read from .env"""
        self.assertIsNotNone(Config.DB_NAME)
        self.assertIsNotNone(Config.DB_HOST)
        self.assertIsNotNone(Config.DB_PORT)
        self.assertIsNotNone(Config.DB_USER)

    def test_02_user_and_profile_relationship(self):
        """Verify 1-to-1 relationship between User and StudentProfile"""
        with self.app.app_context():
            user = User(
                full_name='Bruce Wayne',
                email='bruce@wayne-enterprises.com',
                college='Gotham University',
                degree='B.Tech',
                department='Applied AI',
                semester='8th Semester'
            )
            user.set_password('BatSignal2026!')
            db.session.add(user)
            db.session.flush()

            profile = StudentProfile(
                user_id=user.id,
                university='Gotham University',
                major='Robotics & AI',
                graduation_year=2026,
                gpa=3.95,
                bio='Billionaire student developing autonomous navigation systems.',
                target_role='Computer Vision Intern',
                cluster_id=1,
                cluster_name='AI & Robotics Specialist'
            )
            db.session.add(profile)
            db.session.commit()

            # Retrieve and assert
            fetched_user = User.query.filter_by(email='bruce@wayne-enterprises.com').first()
            self.assertIsNotNone(fetched_user.profile)
            self.assertEqual(fetched_user.profile.university, 'Gotham University')
            self.assertEqual(fetched_user.profile.cluster_name, 'AI & Robotics Specialist')

    def test_03_skills_and_student_skills_mapping(self):
        """Verify Skill creation and StudentSkill many-to-many linkage"""
        with self.app.app_context():
            user = User.query.filter_by(email='bruce@wayne-enterprises.com').first()
            
            py_skill = Skill(name='Python Advanced', category='Programming Language')
            db.session.add(py_skill)
            db.session.flush()

            link = StudentSkill(
                user_id=user.id,
                skill_id=py_skill.id,
                source='resume_extracted',
                proficiency='advanced'
            )
            db.session.add(link)
            db.session.commit()

            self.assertEqual(len(user.skills), 1)
            self.assertEqual(user.skills[0].skill.name, 'Python Advanced')

    def test_04_internship_and_required_skills(self):
        """Verify Internship and InternshipSkill mapping"""
        with self.app.app_context():
            internship = Internship(
                title='Robotics AI Intern',
                company='Wayne Aerospace',
                location='Gotham City',
                internship_type='Hybrid',
                stipend='$1500/mo',
                description='Work on real-time computer vision inference.'
            )
            db.session.add(internship)
            db.session.flush()

            skill = Skill.query.filter_by(name='Python Advanced').first()
            req = InternshipSkill(
                internship_id=internship.id,
                skill_id=skill.id,
                is_mandatory=True
            )
            db.session.add(req)
            db.session.commit()

            fetched = db.session.get(Internship, internship.id)
            self.assertEqual(len(fetched.required_skills), 1)
            self.assertEqual(fetched.required_skills[0].skill.name, 'Python Advanced')

    def test_05_resume_record_and_json_serialization(self):
        """Verify ResumeRecord text extraction and JSON skills methods"""
        with self.app.app_context():
            user = User.query.filter_by(email='bruce@wayne-enterprises.com').first()
            resume = ResumeRecord(
                user_id=user.id,
                filename='Wayne_Resume_2026.pdf',
                file_path='/uploads/Wayne_Resume_2026.pdf',
                extracted_text='Experienced in Python, Computer Vision, C++ and Robotics.'
            )
            resume.set_skills(['Python', 'Computer Vision', 'C++', 'Robotics'])
            db.session.add(resume)
            db.session.commit()

            fetched_resume = ResumeRecord.query.filter_by(filename='Wayne_Resume_2026.pdf').first()
            self.assertIn('Computer Vision', fetched_resume.get_skills())
            self.assertEqual(len(fetched_resume.get_skills()), 4)

    def test_06_recommendation_and_skill_gap_analysis(self):
        """Verify Recommendation and SkillGapAnalysis records"""
        with self.app.app_context():
            user = User.query.filter_by(email='bruce@wayne-enterprises.com').first()
            internship = Internship.query.filter_by(title='Robotics AI Intern').first()

            rec = Recommendation(
                user_id=user.id,
                internship_id=internship.id,
                match_score=94.50,
                similarity_score=0.9450,
                matched_skills_count=4,
                missing_skills_count=1
            )
            db.session.add(rec)

            gap = SkillGapAnalysis(
                user_id=user.id,
                internship_id=internship.id,
                coverage_percentage=80.00
            )
            gap.set_skills(['Python', 'Robotics'], ['TensorFlow'])
            db.session.add(gap)
            db.session.commit()

            fetched_rec = Recommendation.query.filter_by(user_id=user.id, internship_id=internship.id).first()
            self.assertEqual(float(fetched_rec.match_score), 94.50)

            fetched_gap = SkillGapAnalysis.query.filter_by(user_id=user.id, internship_id=internship.id).first()
            self.assertEqual(fetched_gap.get_missing_skills(), ['TensorFlow'])

    def test_07_learning_roadmap_and_progress_milestones(self):
        """Verify LearningRoadmap and nested LearningProgress records"""
        with self.app.app_context():
            user = User.query.filter_by(email='bruce@wayne-enterprises.com').first()
            skill = Skill.query.filter_by(name='Python Advanced').first()

            roadmap = LearningRoadmap(
                user_id=user.id,
                title='Autonomous Systems Path',
                target_role='Robotics AI Intern',
                total_milestones=2,
                completed_milestones=1
            )
            db.session.add(roadmap)
            db.session.flush()

            milestone1 = LearningProgress(
                roadmap_id=roadmap.id,
                skill_id=skill.id,
                milestone_name='Module 1: Advanced Python & PyTorch',
                description='Master tensor manipulations and computational graphs.',
                progress_percentage=100,
                status='completed'
            )
            db.session.add(milestone1)
            db.session.commit()

            fetched_roadmap = db.session.get(LearningRoadmap, roadmap.id)
            self.assertEqual(len(fetched_roadmap.milestones), 1)
            self.assertEqual(fetched_roadmap.milestones[0].status, 'completed')

    def test_08_cascading_delete_integrity(self):
        """Verify deleting a User cascades to profile, skills, resumes, recommendations, and roadmaps"""
        with self.app.app_context():
            user = User.query.filter_by(email='bruce@wayne-enterprises.com').first()
            user_id = user.id

            db.session.delete(user)
            db.session.commit()

            # Ensure related entities are cleanly removed
            self.assertIsNone(StudentProfile.query.filter_by(user_id=user_id).first())
            self.assertEqual(StudentSkill.query.filter_by(user_id=user_id).count(), 0)
            self.assertEqual(ResumeRecord.query.filter_by(user_id=user_id).count(), 0)
            self.assertEqual(Recommendation.query.filter_by(user_id=user_id).count(), 0)
            self.assertEqual(SkillGapAnalysis.query.filter_by(user_id=user_id).count(), 0)
            self.assertEqual(LearningRoadmap.query.filter_by(user_id=user_id).count(), 0)

if __name__ == '__main__':
    unittest.main()
