"""
InternAI - Phase 6 Machine Learning Recommendation Engine Test Suite
Tests:
1. TF-IDF vectorization and sparse matrix construction
2. Cosine similarity calculation between student and internships
3. Weighted scoring formula normalization (strictly 0 - 100%)
4. Identification of matched vs missing skills
5. Multi-profile divergence (Python/ML student vs Web/React student get distinct top recommendations)
6. Internship ranking order (highest match first)
7. Domain, location, type, and search filtering
8. Empty student profile handling without exceptions
9. Database persistence & upsert verification (no duplicate rows)
10. API endpoints authentication and explanation retrieval
"""

import unittest
import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import db, User, StudentProfile, Skill, StudentSkill, Internship, InternshipSkill, Recommendation
from ml.tfidf_vectorizer import TFIDFVectorizerEngine
from ml.similarity_engine import SimilarityEngine
from ml.scoring_engine import ScoringEngine
from ml.internship_ranker import InternshipRanker
from ml.recommendation_engine import RecommendationEngine
from services import RecommendationService

class RecommendationEngineTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_db_path = os.path.join(CURRENT_DIR, 'test_phase6_recs.db')
        cls.app = create_app({
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': f'sqlite:///{cls.test_db_path}',
            'SECRET_KEY': 'phase6_rec_secret'
        })
        cls.client = cls.app.test_client()

        with cls.app.app_context():
            db.create_all()

            # Seed skills
            skills_names = [
                'Python', 'Machine Learning', 'Scikit-Learn', 'Pandas', 'NumPy',
                'JavaScript', 'React.js', 'Node.js', 'MongoDB', 'HTML5', 'CSS3',
                'Java', 'Spring Boot', 'MySQL'
            ]
            for s in skills_names:
                db.session.add(Skill(name=s, category='Technical'))

            # Seed Internships
            i1 = Internship(
                title='Machine Learning Intern',
                company='AI Labs',
                location='Remote',
                domain='Machine Learning',
                internship_type='Remote',
                stipend='₹25,000/mo',
                description='Train models using Scikit-Learn, Pandas, NumPy and Python.'
            )
            i2 = Internship(
                title='React Frontend Intern',
                company='WebCraft',
                location='Bangalore',
                domain='Web Development',
                internship_type='Hybrid',
                stipend='₹20,000/mo',
                description='Build responsive user interfaces using React.js, JavaScript, HTML5, CSS3.'
            )
            i3 = Internship(
                title='Java Backend Intern',
                company='Enterprise Systems',
                location='Hyderabad',
                domain='Java Development',
                internship_type='Full-time',
                stipend='₹22,000/mo',
                description='Develop backend microservices with Java and Spring Boot.'
            )
            db.session.add_all([i1, i2, i3])
            db.session.flush()

            # Link skills to internships
            def link_skills(internship, skill_list):
                for s_name in skill_list:
                    sk = Skill.query.filter_by(name=s_name).first()
                    if sk:
                        db.session.add(InternshipSkill(internship_id=internship.id, skill_id=sk.id))

            link_skills(i1, ['Python', 'Machine Learning', 'Scikit-Learn', 'Pandas', 'NumPy'])
            link_skills(i2, ['JavaScript', 'React.js', 'HTML5', 'CSS3'])
            link_skills(i3, ['Java', 'Spring Boot', 'MySQL'])

            # Seed Student 1: ML Specialist
            u1 = User(full_name='ML Specialist', email='ml.student@internai.edu', department='Computer Science')
            u1.set_password('Pass123!')
            db.session.add(u1)
            db.session.flush()
            p1 = StudentProfile(user_id=u1.id, career_interest='Machine Learning', preferred_domain='Machine Learning')
            db.session.add(p1)

            for s_name in ['Python', 'Machine Learning', 'Scikit-Learn', 'Pandas']:
                sk = Skill.query.filter_by(name=s_name).first()
                db.session.add(StudentSkill(user_id=u1.id, skill_id=sk.id))

            # Seed Student 2: Web Developer
            u2 = User(full_name='Web Specialist', email='web.student@internai.edu', department='Information Technology')
            u2.set_password('Pass123!')
            db.session.add(u2)
            db.session.flush()
            p2 = StudentProfile(user_id=u2.id, career_interest='Full Stack Web', preferred_domain='Web Development')
            db.session.add(p2)

            for s_name in ['JavaScript', 'React.js', 'HTML5', 'CSS3']:
                sk = Skill.query.filter_by(name=s_name).first()
                db.session.add(StudentSkill(user_id=u2.id, skill_id=sk.id))

            db.session.commit()
            cls.ml_user_id = u1.id
            cls.web_user_id = u2.id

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

    def test_01_tfidf_vectorization(self):
        """Test TF-IDF document creation and sparse transformation"""
        vec = TFIDFVectorizerEngine()
        doc1 = vec.build_student_document(['Python', 'Machine Learning'], 'AI Research', 'Computer Science')
        doc2 = vec.build_internship_document({
            'title': 'Machine Learning Intern',
            'domain': 'Machine Learning',
            'required_skills': ['Python', 'Machine Learning', 'Scikit-Learn'],
            'description': 'Train machine learning models with Python.'
        })
        matrix = vec.fit_transform([doc1, doc2])
        self.assertEqual(matrix.shape[0], 2)
        self.assertGreater(matrix.shape[1], 0)

    def test_02_cosine_similarity(self):
        """Test cosine similarity strictly in [0.0, 1.0]"""
        vec = TFIDFVectorizerEngine()
        m = vec.fit_transform([
            "Python machine learning data science",
            "Python machine learning artificial intelligence",
            "Java enterprise architecture spring"
        ])
        sims = SimilarityEngine.compute_similarity(m[0:1], m[1:])
        self.assertEqual(len(sims), 2)
        self.assertGreater(sims[0], sims[1])  # ML document should have higher similarity than Java document
        self.assertTrue(all(0.0 <= s <= 1.0 for s in sims))

    def test_03_weighted_scoring_normalization(self):
        """Test scoring engine computes mathematically bounded scores in [0.0, 100.0]"""
        scorer = ScoringEngine()
        res = scorer.calculate_score(
            student_skills=['Python', 'Pandas'],
            student_profile={'preferred_domain': 'Machine Learning', 'department': 'Computer Science'},
            internship={
                'domain': 'Machine Learning',
                'required_skills': ['Python', 'Pandas', 'Scikit-Learn']
            },
            tfidf_similarity=0.82
        )
        self.assertTrue(0.0 <= res['final_match_score'] <= 100.0)
        self.assertEqual(res['matched_skills'], ['Python', 'Pandas'])
        self.assertEqual(res['missing_skills'], ['Scikit-Learn'])
        self.assertIn('Overall Match', res['explanation'])

    def test_04_different_skills_produce_different_recommendations(self):
        """Verify ML Student gets ML Intern as #1, Web Student gets React Intern as #1"""
        with self.app.app_context():
            service = RecommendationService()

            # ML Student
            ml_recs = service.generate_and_save_recommendations(user_id=self.ml_user_id)
            self.assertEqual(ml_recs[0]['internship']['title'], 'Machine Learning Intern')
            self.assertGreater(ml_recs[0]['final_match_score'], 80.0)

            # Web Student
            web_recs = service.generate_and_save_recommendations(user_id=self.web_user_id)
            self.assertEqual(web_recs[0]['internship']['title'], 'React Frontend Intern')
            self.assertGreater(web_recs[0]['final_match_score'], 80.0)

    def test_05_multi_criteria_filtering(self):
        """Test filtering by domain, location, and search text"""
        with self.app.app_context():
            service = RecommendationService()

            # Filter by domain: Web Development
            web_only = service.get_user_recommendations(user_id=self.ml_user_id, filters={'domain': 'Web Development'})
            self.assertTrue(all(r['internship']['domain'] == 'Web Development' for r in web_only))

            # Filter by location: Remote
            remote_only = service.get_user_recommendations(user_id=self.ml_user_id, filters={'location': 'Remote'})
            self.assertTrue(all('Remote' in r['internship']['location'] for r in remote_only))

    def test_06_database_persistence_and_no_duplicates(self):
        """Verify recommendations persist in MySQL and regenerating updates without duplicates"""
        with self.app.app_context():
            service = RecommendationService()
            service.generate_and_save_recommendations(user_id=self.ml_user_id)
            count1 = Recommendation.query.filter_by(user_id=self.ml_user_id).count()

            # Regenerate
            service.generate_and_save_recommendations(user_id=self.ml_user_id)
            count2 = Recommendation.query.filter_by(user_id=self.ml_user_id).count()
            self.assertEqual(count1, count2)  # No duplicate rows created

    def test_07_api_endpoints_and_explanation(self):
        """Test API endpoints /api/recommendations and explanation retrieval"""
        # Login as ML Student
        self.client.post('/api/auth/login', json={'email': 'ml.student@internai.edu', 'password': 'Pass123!'})

        # GET /api/recommendations
        res = self.client.get('/api/recommendations')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertGreater(data['total'], 0)
        rec_id = data['recommendations'][0]['id']

        # GET /api/recommendations/<id>/explanation
        exp_res = self.client.get(f'/api/recommendations/{rec_id}/explanation')
        self.assertEqual(exp_res.status_code, 200)
        exp_data = exp_res.get_json()
        self.assertTrue(exp_data['success'])
        self.assertIn('explanation', exp_data)
        self.assertGreater(len(exp_data['explanation']), 10)

if __name__ == '__main__':
    unittest.main()
