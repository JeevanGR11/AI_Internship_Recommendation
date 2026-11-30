"""
InternAI - Internship Application Model
Tracks student internship applications, recruitment status lifecycles,
interview schedules, feedback notes, and timeline milestones.
"""

from datetime import datetime, timezone
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

VALID_STATUSES = [
    'Saved',
    'Applied',
    'Assessment',
    'Interview Scheduled',
    'Interview Completed',
    'Selected',
    'Rejected',
    'Withdrawn'
]

STATUS_PROGRESS_INDEX = {
    'Saved': 1,
    'Applied': 2,
    'Assessment': 3,
    'Interview Scheduled': 4,
    'Interview Completed': 4,
    'Selected': 5,
    'Rejected': 5,
    'Withdrawn': 0
}

class InternshipApplication(db.Model):
    __tablename__ = 'internship_applications'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internships.id', ondelete='CASCADE'), nullable=False)

    status = db.Column(db.String(30), default='Saved', nullable=False)
    application_date = db.Column(db.DateTime, nullable=True)
    interview_date = db.Column(db.DateTime, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    interview_feedback = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    # Prevent duplicate active application entries for the same student & internship
    __table_args__ = (
        db.UniqueConstraint('user_id', 'internship_id', name='uq_user_internship_app'),
    )

    # Relationships
    user = db.relationship('User', backref=db.backref('internship_applications', cascade='all, delete-orphan'))
    internship = db.relationship('Internship', backref=db.backref('student_applications', cascade='all, delete-orphan'))

    def to_dict(self):
        intern = self.internship
        intern_dict = intern.to_dict() if intern and hasattr(intern, 'to_dict') else {
            'id': self.internship_id,
            'title': intern.title if intern else 'Internship Opportunity',
            'company': intern.company if intern else 'Company',
            'domain': intern.domain if intern else 'Software Development',
            'location': intern.location if intern else 'Remote',
            'internship_type': intern.internship_type if intern else 'Remote',
            'stipend': intern.stipend if intern else 'Competitive',
            'application_deadline': intern.application_deadline.isoformat() if intern and intern.application_deadline else None
        } if intern else {}

        return {
            'id': self.id,
            'user_id': self.user_id,
            'internship_id': self.internship_id,
            'internship': intern_dict,
            'internship_title': intern.title if intern else 'Internship Opportunity',
            'company': intern.company if intern else 'Company',
            'domain': intern.domain if intern else 'Software Development',
            'location': intern.location if intern else 'Remote',
            'internship_type': intern.internship_type if intern else 'Remote',
            'stipend': intern.stipend if intern else 'Unpaid',
            'application_url': intern.application_url if intern else '',
            'application_deadline': intern.application_deadline.isoformat() if intern and intern.application_deadline else None,
            'status': self.status,
            'timeline_stage': STATUS_PROGRESS_INDEX.get(self.status, 1),
            'stage_index': STATUS_PROGRESS_INDEX.get(self.status, 1),
            'application_date': self.application_date.isoformat() if self.application_date else None,
            'interview_date': self.interview_date.isoformat() if self.interview_date else None,
            'notes': self.notes or '',
            'interview_feedback': self.interview_feedback or '',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<InternshipApplication #{self.id} Student:{self.user_id} Intern:{self.internship_id} Status:{self.status}>"
