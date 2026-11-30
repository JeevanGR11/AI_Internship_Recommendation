"""
InternAI - Database Initializer & Migration Utility
Connects to MySQL, creates database & tables, and imports benchmark dataset CSVs.
"""

import os
import sys
import csv
import pymysql
from sqlalchemy import inspect, text

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(CURRENT_DIR, '..'))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from config import Config
from models import (
    db, User, StudentProfile, Skill, StudentSkill, 
    Internship, InternshipSkill, ResumeRecord, 
    Recommendation, SkillGapAnalysis, LearningRoadmap, LearningProgress
)

def ensure_schema_migrations():
    """Runs safe ALTER TABLE checks to ensure newly introduced Phase 8 & Phase 9 columns exist."""
    try:
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()

        if 'skills' in tables:
            cols = [c['name'] for c in inspector.get_columns('skills')]
            if 'aliases_json' not in cols:
                db.session.execute(text("ALTER TABLE skills ADD COLUMN aliases_json TEXT DEFAULT '[]'"))
                db.session.commit()
                print("[Migration] Added aliases_json column to skills table.")

        if 'users' in tables:
            cols = [c['name'] for c in inspector.get_columns('users')]
            if 'is_active' not in cols:
                db.session.execute(text("ALTER TABLE users ADD COLUMN is_active BOOLEAN DEFAULT 1"))
                db.session.commit()
                print("[Migration] Added is_active column to users table.")

        if 'internships' in tables:
            cols = [c['name'] for c in inspector.get_columns('internships')]
            if 'duration' not in cols:
                db.session.execute(text("ALTER TABLE internships ADD COLUMN duration VARCHAR(50)"))
            if 'application_deadline' not in cols:
                db.session.execute(text("ALTER TABLE internships ADD COLUMN application_deadline DATETIME"))
            if 'application_url' not in cols:
                db.session.execute(text("ALTER TABLE internships ADD COLUMN application_url VARCHAR(500)"))
            if 'eligibility_criteria' not in cols:
                db.session.execute(text("ALTER TABLE internships ADD COLUMN eligibility_criteria TEXT"))
            if 'education_requirements' not in cols:
                db.session.execute(text("ALTER TABLE internships ADD COLUMN education_requirements TEXT"))
            db.session.commit()
            print("[Migration] Verified extended columns on internships table.")

        if 'skill_gap_analysis' in tables:
            cols = [c['name'] for c in inspector.get_columns('skill_gap_analysis')]
            if 'required_coverage_percentage' not in cols:
                db.session.execute(text("ALTER TABLE skill_gap_analysis ADD COLUMN required_coverage_percentage DECIMAL(5,2)"))
            if 'preferred_coverage_percentage' not in cols:
                db.session.execute(text("ALTER TABLE skill_gap_analysis ADD COLUMN preferred_coverage_percentage DECIMAL(5,2)"))
            if 'missing_required_json' not in cols:
                db.session.execute(text("ALTER TABLE skill_gap_analysis ADD COLUMN missing_required_json TEXT"))
            if 'missing_preferred_json' not in cols:
                db.session.execute(text("ALTER TABLE skill_gap_analysis ADD COLUMN missing_preferred_json TEXT"))
            db.session.commit()
            print("[Migration] Verified extended columns on skill_gap_analysis table.")
    except Exception as e:
        print(f"[Migration Notice] Schema check: {e}")

def create_mysql_database_if_needed():
    """Attempts to connect to MySQL server and execute CREATE DATABASE if it doesn't exist."""
    try:
        connection = pymysql.connect(
            host=Config.DB_HOST,
            port=int(Config.DB_PORT),
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            charset='utf8mb4',
            connect_timeout=2
        )
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{Config.DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        connection.commit()
        connection.close()
        print(f"[MySQL] Verified / created database `{Config.DB_NAME}` successfully.")
        return True
    except Exception as e:
        print(f"[MySQL Notice] Could not auto-create database on MySQL server: {e}")
        return False

def seed_skills_from_csv():
    csv_path = os.path.join(PROJECT_DIR, 'dataset', 'skills.csv')
    if not os.path.exists(csv_path):
        print(f"[Dataset] skills.csv not found at {csv_path}")
        return 0

    count = 0
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row['skill_name'].strip()
            category = row['category'].strip()
            existing = Skill.query.filter_by(name=name).first()
            if not existing:
                skill = Skill(name=name, category=category)
                db.session.add(skill)
                count += 1
    db.session.commit()
    print(f"[Dataset] Seeded {count} new technical skills from skills.csv.")
    return count

def seed_internships_from_csv():
    csv_path = os.path.join(PROJECT_DIR, 'dataset', 'internships.csv')
    if not os.path.exists(csv_path):
        print(f"[Dataset] internships.csv not found at {csv_path}")
        return 0

    count = 0
    with open(csv_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = row['title'].strip()
            company = row['company'].strip()
            location = row['location'].strip()
            domain = row.get('domain', 'Software Development').strip()
            internship_type = row['type'].strip()
            stipend = row['stipend'].strip()
            desc = row['description'].strip()
            req_skills_raw = row['required_skills'].strip()

            existing = Internship.query.filter_by(title=title, company=company).first()
            if not existing:
                internship = Internship(
                    title=title,
                    company=company,
                    location=location,
                    domain=domain,
                    internship_type=internship_type,
                    stipend=stipend,
                    description=desc,
                    is_active=True
                )
                db.session.add(internship)
                db.session.flush()

                # Map required skills
                for skill_name in req_skills_raw.split(','):
                    s_clean = skill_name.strip()
                    if s_clean:
                        skill_obj = Skill.query.filter(Skill.name.ilike(s_clean)).first()
                        if not skill_obj:
                            skill_obj = Skill(name=s_clean, category='General Technical')
                            db.session.add(skill_obj)
                            db.session.flush()

                        link = InternshipSkill(
                            internship_id=internship.id,
                            skill_id=skill_obj.id,
                            is_mandatory=True
                        )
                        db.session.add(link)
                count += 1
    db.session.commit()
    print(f"[Dataset] Seeded {count} benchmark internships with skill linkages from internships.csv.")
    return count

def seed_default_accounts():
    student = User.query.filter_by(email='alex.johnson@internai.edu').first()
    if not student:
        student = User(
            full_name='Alex Johnson',
            email='alex.johnson@internai.edu',
            mobile='+91 9876543210',
            college='Institute of Technology',
            degree='B.Tech',
            department='Computer Science & AI',
            semester='6th Semester',
            role='student'
        )
        student.set_password('password123')
        db.session.add(student)
        db.session.flush()

        profile = StudentProfile(
            user_id=student.id,
            university='Institute of Technology',
            major='Computer Science & AI',
            graduation_year=2026,
            gpa=3.85,
            bio='Passionate about Machine Learning, Data Analytics, and predictive algorithms.',
            target_role='Machine Learning Intern',
            cluster_id=2,
            cluster_name='Data Science & AI Specialist'
        )
        db.session.add(profile)
        print("[Accounts] Created default student: alex.johnson@internai.edu / password123")

    admin = User.query.filter_by(email='admin@internai.edu').first()
    if not admin:
        admin = User(
            full_name='Administrator',
            email='admin@internai.edu',
            mobile='+91 9999900000',
            college='InternAI Administration',
            degree='Staff',
            department='Academic Operations',
            semester='Staff',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        print("[Accounts] Created default admin: admin@internai.edu / admin123")

    # Demo Student for Presentation ('demo' / 'Demo@123')
    demo = User.query.filter((User.email == 'demo') | (User.email == 'demo@internai.local')).first()
    if not demo:
        demo = User(
            full_name='Demo Student',
            email='demo',
            mobile='+91 9876543210',
            college='National Institute of Technology',
            degree='B.Tech',
            department='Computer Science & AI',
            semester='6th Semester',
            role='student',
            is_active=True
        )
        demo.set_password('Demo@123')
        db.session.add(demo)
        db.session.flush()

        profile = StudentProfile(
            user_id=demo.id,
            university='National Institute of Technology',
            major='Computer Science & AI',
            graduation_year=2026,
            gpa=3.85,
            bio='Demonstration student account for InternAI evaluation and presentation.',
            target_role='Machine Learning Intern',
            career_interest='Machine Learning',
            preferred_domain='Machine Learning',
            cluster_id=2,
            cluster_name='Data Science & AI Specialist'
        )
        db.session.add(profile)
        print("[Accounts] Created demonstration student: demo / Demo@123 (Role: student)")
    else:
        demo.set_password('Demo@123')
        demo.role = 'student'
        demo.is_active = True
        print("[Accounts] Verified & updated demonstration student: demo / Demo@123 (Role: student)")

    db.session.commit()

def run_database_initialization():
    print("=" * 70)
    print("InternAI - Initializing Relational Database Schema & Data Seeding")
    print("=" * 70)

    # 1. Probe & auto-create MySQL database if running
    create_mysql_database_if_needed()

    # 2. Build Flask Application with models
    app = create_app()

    with app.app_context():
        # 3. Create all tables
        print("[Schema] Generating tables via SQLAlchemy...")
        db.create_all()
        ensure_schema_migrations()
        print("[Schema] All 11 tables verified and mapped.")

        # 4. Import seed datasets
        seed_skills_from_csv()
        seed_internships_from_csv()
        seed_default_accounts()

        # 5. Summary statistics
        total_users = User.query.count()
        total_skills = Skill.query.count()
        total_internships = Internship.query.count()
        
        print("-" * 70)
        print("DATABASE INITIALIZATION COMPLETE:")
        print(f"  • Registered Users:      {total_users}")
        print(f"  • Curated Skills:        {total_skills}")
        print(f"  • Active Internships:    {total_internships}")
        print(f"  • Storage Engine:        {app.config['SQLALCHEMY_DATABASE_URI'].split('://')[0]}")
        print("=" * 70)

if __name__ == '__main__':
    run_database_initialization()
