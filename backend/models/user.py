from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    mobile = db.Column(db.String(20), nullable=True)
    college = db.Column(db.String(150), nullable=True)
    degree = db.Column(db.String(100), nullable=True)
    department = db.Column(db.String(100), nullable=True)
    semester = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='student', nullable=False)  # student, admin
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    # Relationships
    profile = db.relationship('StudentProfile', backref='user', uselist=False, cascade='all, delete-orphan')
    skills = db.relationship('StudentSkill', backref='user', cascade='all, delete-orphan')
    resumes = db.relationship('ResumeRecord', backref='user', cascade='all, delete-orphan')
    recommendations = db.relationship('Recommendation', backref='user', cascade='all, delete-orphan')
    skill_gap_analyses = db.relationship('SkillGapAnalysis', backref='user', cascade='all, delete-orphan')
    roadmaps = db.relationship('LearningRoadmap', backref='user', cascade='all, delete-orphan')

    def set_password(self, password: str):
        """Hashes the plain password using Werkzeug."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verifies plain password against stored hash."""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        """Serializes user info for JSON responses."""
        return {
            'id': self.id,
            'full_name': self.full_name,
            'email': self.email,
            'mobile': self.mobile,
            'college': self.college,
            'degree': self.degree,
            'department': self.department,
            'semester': self.semester,
            'role': self.role,
            'is_active': self.is_active if self.is_active is not None else True,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
