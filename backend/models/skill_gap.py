from datetime import datetime, timezone
import json
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class SkillGapAnalysis(db.Model):
    __tablename__ = 'skill_gap_analysis'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internships.id', ondelete='CASCADE'), nullable=False)
    coverage_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    required_coverage_percentage = db.Column(db.Numeric(5, 2), nullable=True)
    preferred_coverage_percentage = db.Column(db.Numeric(5, 2), nullable=True)
    existing_skills_json = db.Column(db.Text, nullable=True)
    missing_skills_json = db.Column(db.Text, nullable=True)
    missing_required_json = db.Column(db.Text, nullable=True)
    missing_preferred_json = db.Column(db.Text, nullable=True)
    analyzed_at = db.Column(db.DateTime, default=utc_now)

    def set_skills(self, existing_skills, missing_skills, missing_required=None, missing_preferred=None):
        self.existing_skills_json = json.dumps(existing_skills)
        self.missing_skills_json = json.dumps(missing_skills)
        if missing_required is not None:
            self.missing_required_json = json.dumps(missing_required)
        if missing_preferred is not None:
            self.missing_preferred_json = json.dumps(missing_preferred)

    def get_existing_skills(self):
        if not self.existing_skills_json:
            return []
        try:
            return json.loads(self.existing_skills_json)
        except Exception:
            return []

    def get_matched_skills(self):
        items = self.get_existing_skills()
        res = []
        for s in items:
            if isinstance(s, dict):
                res.append(s.get('skill_name') or s.get('name') or str(s))
            else:
                res.append(str(s))
        return res

    def get_missing_skills(self):
        if not self.missing_skills_json:
            return []
        try:
            items = json.loads(self.missing_skills_json)
            res = []
            for s in items:
                if isinstance(s, dict):
                    res.append(s.get('skill_name') or s.get('name') or str(s))
                else:
                    res.append(str(s))
            return res
        except Exception:
            return []

    def get_missing_required(self):
        if not self.missing_required_json:
            return [s for s in self.get_missing_skills() if s.get('is_mandatory', True)]
        try:
            return json.loads(self.missing_required_json)
        except Exception:
            return []

    def get_missing_preferred(self):
        if not self.missing_preferred_json:
            return [s for s in self.get_missing_skills() if not s.get('is_mandatory', True)]
        try:
            return json.loads(self.missing_preferred_json)
        except Exception:
            return []

    def to_dict(self):
        req_cov = float(self.required_coverage_percentage) if self.required_coverage_percentage is not None else float(self.coverage_percentage or 0.0)
        pref_cov = float(self.preferred_coverage_percentage) if self.preferred_coverage_percentage is not None else 0.0
        return {
            'id': self.id,
            'user_id': self.user_id,
            'student_id': self.user_id,
            'internship_id': self.internship_id,
            'internship_title': self.internship.title if self.internship else None,
            'company': self.internship.company if self.internship else None,
            'domain': self.internship.domain if self.internship else None,
            'coverage_percentage': float(self.coverage_percentage) if self.coverage_percentage is not None else 0.0,
            'required_coverage_percentage': req_cov,
            'preferred_coverage_percentage': pref_cov,
            'matched_skills': self.get_existing_skills(),
            'missing_skills': self.get_missing_skills(),
            'missing_required_skills': self.get_missing_required(),
            'missing_preferred_skills': self.get_missing_preferred(),
            'analysis_date': self.analyzed_at.isoformat() if self.analyzed_at else None,
            'analyzed_at': self.analyzed_at.isoformat() if self.analyzed_at else None
        }

    def __repr__(self):
        return f"<SkillGapAnalysis User:{self.user_id} Internship:{self.internship_id} Coverage:{self.coverage_percentage}%>"
