from datetime import datetime, timezone
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class StudentProfile(db.Model):
    __tablename__ = 'student_profiles'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), unique=True, nullable=False)
    
    # Academic & Personal Details
    university = db.Column(db.String(150), nullable=True)
    major = db.Column(db.String(100), nullable=True)
    graduation_year = db.Column(db.Integer, nullable=True)
    gpa = db.Column(db.Numeric(3, 2), nullable=True)
    
    # Professional Information
    career_interest = db.Column(db.String(120), nullable=True)
    preferred_domain = db.Column(db.String(120), nullable=True)
    experience_level = db.Column(db.String(50), default='Student / Fresher')
    github_url = db.Column(db.String(255), nullable=True)
    linkedin_url = db.Column(db.String(255), nullable=True)
    portfolio_url = db.Column(db.String(255), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    target_role = db.Column(db.String(100), nullable=True)
    
    # Machine Learning Cohort Cluster
    cluster_id = db.Column(db.Integer, default=-1)
    cluster_name = db.Column(db.String(100), default='Unclustered')
    
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'university': self.university,
            'major': self.major,
            'graduation_year': self.graduation_year,
            'gpa': float(self.gpa) if self.gpa is not None else None,
            'career_interest': self.career_interest,
            'preferred_domain': self.preferred_domain,
            'experience_level': self.experience_level,
            'github_url': self.github_url,
            'linkedin_url': self.linkedin_url,
            'portfolio_url': self.portfolio_url,
            'bio': self.bio,
            'target_role': self.target_role,
            'cluster_id': self.cluster_id,
            'cluster_name': self.cluster_name,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<StudentProfile UserID:{self.user_id} Cluster:{self.cluster_name}>"
