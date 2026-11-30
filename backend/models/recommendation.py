from datetime import datetime, timezone
import json
from sqlalchemy.ext.hybrid import hybrid_property
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class Recommendation(db.Model):
    __tablename__ = 'recommendations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internships.id', ondelete='CASCADE'), nullable=False)
    
    match_score = db.Column(db.Numeric(5, 2), nullable=False)  # 0.00 to 100.00 %
    similarity_score = db.Column(db.Numeric(7, 4), nullable=False)  # TF-IDF cosine similarity 0.0 to 1.0
    
    matched_skills_count = db.Column(db.Integer, default=0)
    missing_skills_count = db.Column(db.Integer, default=0)
    
    matched_skills_json = db.Column(db.Text, nullable=True)
    missing_skills_json = db.Column(db.Text, nullable=True)
    explanation = db.Column(db.Text, nullable=True)
    
    calculated_at = db.Column(db.DateTime, default=utc_now)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'internship_id', name='uq_user_rec'),
    )

    def set_skills(self, matched_skills, missing_skills):
        self.matched_skills_json = json.dumps(matched_skills)
        self.missing_skills_json = json.dumps(missing_skills)
        self.matched_skills_count = len(matched_skills)
        self.missing_skills_count = len(missing_skills)

    def get_matched_skills(self):
        if not self.matched_skills_json:
            return []
        try:
            return json.loads(self.matched_skills_json)
        except Exception:
            return []

    def get_missing_skills(self):
        if not self.missing_skills_json:
            return []
        try:
            return json.loads(self.missing_skills_json)
        except Exception:
            return []

    @hybrid_property
    def created_at(self):
        return self.calculated_at

    @created_at.setter
    def created_at(self, val):
        self.calculated_at = val

    def to_dict(self):
        internship_obj = self.internship
        return {
            'id': self.id,
            'user_id': self.user_id,
            'internship_id': self.internship_id,
            'match_score': float(self.match_score) if self.match_score is not None else 0.0,
            'similarity_score': float(self.similarity_score) if self.similarity_score is not None else 0.0,
            'matched_skills_count': self.matched_skills_count,
            'missing_skills_count': self.missing_skills_count,
            'matched_skills': self.get_matched_skills(),
            'missing_skills': self.get_missing_skills(),
            'explanation': self.explanation or '',
            'calculated_at': self.calculated_at.isoformat() if self.calculated_at else None,
            'internship': internship_obj.to_dict() if internship_obj else None
        }

    def __repr__(self):
        return f"<Recommendation User:{self.user_id} Internship:{self.internship_id} Match:{self.match_score}%>"
