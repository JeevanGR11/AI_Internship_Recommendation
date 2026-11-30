"""
InternAI - Demo Student Account Seeder
Safely creates or updates the dedicated demo student account:
  Username: demo
  Password: Demo@123
  Role:     student
Stores the password using PBKDF2-SHA256 salted password hashing.
Repeatable and idempotent without creating duplicate accounts.
"""

import sys
import os

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import db, User, StudentProfile, Skill, StudentSkill


def seed_demo_student():
    app = create_app()
    with app.app_context():
        # Search for existing demo account
        demo_user = User.query.filter(
            (User.email == 'demo') | (User.email == 'demo@internai.local')
        ).first()

        if not demo_user:
            demo_user = User(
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
            demo_user.set_password('Demo@123')
            db.session.add(demo_user)
            db.session.flush()

            # Create associated profile
            profile = StudentProfile(
                user_id=demo_user.id,
                university='National Institute of Technology',
                major='Computer Science & AI',
                graduation_year=2026,
                gpa=3.85,
                career_interest='Machine Learning',
                preferred_domain='Machine Learning',
                bio='Demonstration student account for InternAI evaluation and presentation.',
                target_role='Machine Learning Intern',
                cluster_id=2,
                cluster_name='Data Science & AI Specialist'
            )
            db.session.add(profile)

            # Attach initial verified skills if skills exist in catalog
            skills_to_attach = ['Python', 'Machine Learning', 'Scikit-Learn', 'SQL', 'Pandas', 'NumPy']
            for s_name in skills_to_attach:
                sk = Skill.query.filter(Skill.name.ilike(s_name)).first()
                if sk:
                    db.session.add(StudentSkill(
                        user_id=demo_user.id,
                        skill_id=sk.id,
                        proficiency='intermediate',
                        source='manual'
                    ))

            db.session.commit()
            print("[Demo Seed] Created new demo student account: 'demo' / 'Demo@123' (Role: student)")
        else:
            # Idempotently update password, ensure role is student and account is active
            demo_user.set_password('Demo@123')
            demo_user.role = 'student'
            demo_user.is_active = True
            
            # Ensure student profile exists
            if not demo_user.profile:
                profile = StudentProfile(
                    user_id=demo_user.id,
                    university='National Institute of Technology',
                    major='Computer Science & AI',
                    graduation_year=2026,
                    gpa=3.85,
                    career_interest='Machine Learning',
                    preferred_domain='Machine Learning',
                    bio='Demonstration student account for InternAI evaluation and presentation.',
                    target_role='Machine Learning Intern'
                )
                db.session.add(profile)

            db.session.commit()
            print("[Demo Seed] Verified & updated existing demo account: 'demo' / 'Demo@123' (Role: student)")

        return demo_user


if __name__ == '__main__':
    seed_demo_student()
