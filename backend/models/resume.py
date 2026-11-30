from datetime import datetime, timezone
import json
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class ResumeRecord(db.Model):
    __tablename__ = 'resume_records'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    extracted_text = db.Column(db.Text, nullable=True)
    extracted_skills_json = db.Column(db.Text, nullable=True)  # Store JSON serialized skill list
    created_at = db.Column(db.DateTime, default=utc_now)

    def set_skills(self, skills_list):
        self.extracted_skills_json = json.dumps(skills_list)

    def get_skills(self):
        if not self.extracted_skills_json:
            return []
        try:
            return json.loads(self.extracted_skills_json)
        except Exception:
            return []

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'filename': self.filename,
            'file_path': self.file_path,
            'extracted_skills': self.get_skills(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<ResumeRecord User:{self.user_id} File:{self.filename}>"
