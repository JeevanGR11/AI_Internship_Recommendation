from datetime import datetime, timezone
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class Internship(db.Model):
    __tablename__ = 'internships'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(150), nullable=False, index=True)
    company = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    domain = db.Column(db.String(100), default='Software Development', nullable=False, index=True)
    internship_type = db.Column(db.String(30), default='Remote')  # Remote, Hybrid, On-site, Full-time, Part-time
    stipend = db.Column(db.String(60), nullable=True)
    duration = db.Column(db.String(60), nullable=True)  # e.g. 3 Months, 6 Months
    application_deadline = db.Column(db.DateTime, nullable=True)
    application_url = db.Column(db.String(255), nullable=True)
    eligibility_criteria = db.Column(db.Text, nullable=True)
    education_requirements = db.Column(db.String(150), nullable=True)
    description = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    required_skills = db.relationship('InternshipSkill', backref='internship', cascade='all, delete-orphan')
    recommendations = db.relationship('Recommendation', backref='internship', cascade='all, delete-orphan')
    gap_analyses = db.relationship('SkillGapAnalysis', backref='internship', cascade='all, delete-orphan')

    @property
    def skills(self):
        return self.required_skills

    def to_dict(self):
        mandatory = [item.skill.name for item in self.required_skills if item.skill and item.is_mandatory]
        preferred = [item.skill.name for item in self.required_skills if item.skill and not item.is_mandatory]
        all_skills = [item.skill.name for item in self.required_skills if item.skill]

        return {
            'id': self.id,
            'title': self.title,
            'company': self.company,
            'location': self.location,
            'domain': self.domain,
            'category': self.domain,
            'internship_type': self.internship_type,
            'work_mode': self.internship_type,
            'stipend': self.stipend,
            'duration': self.duration,
            'application_deadline': self.application_deadline.isoformat() if self.application_deadline else None,
            'application_url': self.application_url,
            'eligibility_criteria': self.eligibility_criteria,
            'education_requirements': self.education_requirements,
            'description': self.description,
            'is_active': self.is_active,
            'required_skills': all_skills,
            'mandatory_skills': mandatory,
            'preferred_skills': preferred,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<Internship {self.title} at {self.company} ({self.domain})>"


class InternshipSkill(db.Model):
    __tablename__ = 'internship_skills'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    internship_id = db.Column(db.Integer, db.ForeignKey('internships.id', ondelete='CASCADE'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.id', ondelete='CASCADE'), nullable=False)
    is_mandatory = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    __table_args__ = (
        db.UniqueConstraint('internship_id', 'skill_id', name='uq_internship_skill'),
    )

    skill = db.relationship('Skill', backref='internship_associations')

    def to_dict(self):
        return {
            'id': self.id,
            'internship_id': self.internship_id,
            'skill_id': self.skill_id,
            'skill_name': self.skill.name if self.skill else None,
            'is_mandatory': self.is_mandatory
        }

    def __repr__(self):
        return f"<InternshipSkill Internship:{self.internship_id} Skill:{self.skill_id}>"
