from datetime import datetime, timezone
import json
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class Skill(db.Model):
    __tablename__ = 'skills'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False)
    aliases_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def set_aliases(self, alias_list):
        if isinstance(alias_list, list):
            self.aliases_json = json.dumps([a.strip() for a in alias_list if a.strip()])
        elif isinstance(alias_list, str):
            self.aliases_json = json.dumps([a.strip() for a in alias_list.split(',') if a.strip()])
        else:
            self.aliases_json = json.dumps([])

    def get_aliases(self):
        if not self.aliases_json:
            return []
        try:
            return json.loads(self.aliases_json)
        except Exception:
            return []

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'aliases': self.get_aliases(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<Skill {self.name} ({self.category})>"


class StudentSkill(db.Model):
    __tablename__ = 'student_skills'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.id', ondelete='CASCADE'), nullable=False)
    source = db.Column(db.String(30), default='resume_extracted')  # resume_extracted, verified, manual, completed_roadmap
    proficiency = db.Column(db.String(20), default='intermediate')  # beginner, intermediate, advanced
    created_at = db.Column(db.DateTime, default=utc_now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'skill_id', name='uq_user_skill'),
    )

    skill = db.relationship('Skill', backref='student_associations')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'skill_id': self.skill_id,
            'skill_name': self.skill.name if self.skill else None,
            'category': self.skill.category if self.skill else None,
            'source': self.source,
            'proficiency': self.proficiency
        }

    def __repr__(self):
        return f"<StudentSkill User:{self.user_id} Skill:{self.skill_id}>"
