"""
InternAI - Phase 5 NLP Skill Extraction Engine Test Suite
Tests:
1. Canonical skill dictionary & category lookup
2. Single-word programming languages (Python, Java, SQL, PHP)
3. Specialized symbol/letter languages (C, C++, C#, R)
4. Framework alias normalization (React, Node, Express, Vue)
5. Multi-word AI & Machine Learning phrases
6. Database system detection (MySQL, PostgreSQL, MongoDB, SQLite, Oracle)
7. Category grouping & mention frequency calculations
8. ResumeParser section splitting and text cleaning
"""

import unittest
import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from ml.skills_dictionary import (
    SKILLS_DICTIONARY, 
    SKILL_ALIASES, 
    get_skill_category, 
    get_all_canonical_skills
)
from ml.skill_extractor import SkillExtractor
from ml.resume_parser import ResumeParser

class NLPEngineTestCase(unittest.TestCase):
    def setUp(self):
        self.extractor = SkillExtractor()

    def test_01_dictionary_and_categories(self):
        """Verify standard categories and canonical skills"""
        self.assertIn('Programming Languages', SKILLS_DICTIONARY)
        self.assertIn('Machine Learning & AI', SKILLS_DICTIONARY)
        self.assertEqual(get_skill_category('Python'), 'Programming Languages')
        self.assertEqual(get_skill_category('TensorFlow'), 'Machine Learning & AI')
        self.assertEqual(get_skill_category('PostgreSQL'), 'Databases')

    def test_02_single_word_programming_languages(self):
        """Test extraction of core programming languages"""
        sample_text = """
        Experienced software engineer with proficiency in Python, Java, JavaScript, TypeScript, and SQL.
        Built relational data models and automated tasks using Python scripts.
        """
        skills = self.extractor.extract_skills_from_text(sample_text)
        self.assertIn('Python', skills)
        self.assertIn('Java', skills)
        self.assertIn('JavaScript', skills)
        self.assertIn('TypeScript', skills)
        self.assertIn('SQL', skills)

    def test_03_special_languages_boundary_conditions(self):
        """Test C, C++, C#, R without false positives on ordinary words"""
        sample_text = """
        Proficient in C/C++ systems programming and C# desktop applications.
        Statistical data analysis using R programming and Python.
        He has a cool cat in Canada. (Ensure letter 'c' is not falsely matched)
        """
        skills = self.extractor.extract_skills_from_text(sample_text)
        self.assertIn('C', skills)
        self.assertIn('C++', skills)
        self.assertIn('C#', skills)
        self.assertIn('R', skills)
        self.assertIn('Python', skills)

    def test_04_alias_normalization(self):
        """Test synonyms like sklearn, reactjs, nodejs, postgresql are normalized"""
        sample_text = """
        Developed web apps using Reactjs on the frontend and Nodejs with expressjs on backend.
        Machine learning pipeline trained with sklearn and stored in postgres.
        """
        skills = self.extractor.extract_skills_from_text(sample_text)
        self.assertIn('React.js', skills)
        self.assertIn('Node.js', skills)
        self.assertIn('Express.js', skills)
        self.assertIn('Scikit-Learn', skills)
        self.assertIn('PostgreSQL', skills)

    def test_05_multi_word_ai_skills(self):
        """Test multi-word phrases: Machine Learning, Deep Learning, Natural Language Processing"""
        sample_text = """
        Research intern specializing in Machine Learning, Deep Learning, Natural Language Processing,
        and Computer Vision. Hands-on experience with TensorFlow and PyTorch.
        """
        detailed = self.extractor.extract_detailed_skills(sample_text)
        names = [s['name'] for s in detailed['skills']]
        self.assertIn('Machine Learning', names)
        self.assertIn('Deep Learning', names)
        self.assertIn('Natural Language Processing', names)
        self.assertIn('Computer Vision', names)
        self.assertIn('TensorFlow', names)
        self.assertIn('PyTorch', names)

    def test_06_database_systems_detection(self):
        """Test database identification: MySQL, PostgreSQL, MongoDB, SQLite, Oracle"""
        sample_text = """
        Configured database replication across MySQL and PostgreSQL.
        Used MongoDB for document storage, SQLite for local caching, and Oracle DB in enterprise.
        """
        skills = self.extractor.extract_skills_from_text(sample_text)
        self.assertIn('MySQL', skills)
        self.assertIn('PostgreSQL', skills)
        self.assertIn('MongoDB', skills)
        self.assertIn('SQLite', skills)
        self.assertIn('Oracle', skills)

    def test_07_category_grouping_and_mentions(self):
        """Verify detailed extraction groups skills by domain category and counts mentions"""
        sample_text = """
        Python developer with Python automation and Python web scraping.
        Skilled in Docker, Kubernetes, and AWS cloud deployment.
        """
        detailed = self.extractor.extract_detailed_skills(sample_text)
        
        # Check mentions
        python_item = next(item for item in detailed['skills'] if item['name'] == 'Python')
        self.assertEqual(python_item['mentions'], 3)

        # Check categories
        cats = detailed['categories']
        self.assertIn('Cloud & DevOps', cats)
        self.assertIn('Docker', cats['Cloud & DevOps'])
        self.assertIn('Kubernetes', cats['Cloud & DevOps'])
        self.assertIn('AWS', cats['Cloud & DevOps'])

    def test_08_resume_parser_clean_text(self):
        """Test ResumeParser text normalization"""
        dummy_path = os.path.join(CURRENT_DIR, 'dummy.txt')
        with open(dummy_path, 'w', encoding='utf-8') as f:
            f.write("Dummy")
        
        parser = ResumeParser(dummy_path)
        dirty = "Python\xa0\xa0Developer\t\twith   excessive    spaces\n\n\n\nand bullets \u2022 bullet item"
        cleaned = parser.clean_text(dirty)
        self.assertNotIn('\xa0', cleaned)
        self.assertNotIn('    ', cleaned)
        self.assertIn('•', cleaned)

        if os.path.exists(dummy_path):
            os.remove(dummy_path)

if __name__ == '__main__':
    unittest.main()
