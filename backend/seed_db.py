"""
InternAI - Database Seeder Utility
Creates initial student and administrator accounts for immediate testing.
"""

import sys
import os

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app
from models import db, User

def seed_demo_accounts():
    app = create_app()
    with app.app_context():
        # Check if demo student exists
        student = User.query.filter_by(email='alex.johnson@internai.edu').first()
        if not student:
            demo_student = User(
                full_name='Alex Johnson',
                email='alex.johnson@internai.edu',
                mobile='+91 9876543210',
                college='Institute of Technology',
                degree='B.Tech',
                department='Computer Science & AI',
                semester='6th Semester',
                role='student'
            )
            demo_student.set_password('password123')
            db.session.add(demo_student)
            print("[Seed] Created default student: alex.johnson@internai.edu / password123")
        else:
            print("[Seed] Demo student alex.johnson@internai.edu already exists.")

        # Check if demo admin exists
        admin = User.query.filter_by(email='admin@internai.edu').first()
        if not admin:
            demo_admin = User(
                full_name='Administrator',
                email='admin@internai.edu',
                mobile='+91 9999900000',
                college='InternAI Central Administration',
                degree='Administration',
                department='Faculty of Engineering',
                semester='Staff',
                role='admin'
            )
            demo_admin.set_password('admin123')
            db.session.add(demo_admin)
            print("[Seed] Created default admin: admin@internai.edu / admin123")
        else:
            print("[Seed] Demo admin admin@internai.edu already exists.")

        db.session.commit()
        print("[Seed] Seeding completed successfully.")

if __name__ == '__main__':
    seed_demo_accounts()
