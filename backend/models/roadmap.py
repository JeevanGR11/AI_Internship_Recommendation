from datetime import datetime, timezone
import json
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class LearningRoadmap(db.Model):
    __tablename__ = 'learning_roadmaps'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    internship_id = db.Column(db.Integer, db.ForeignKey('internships.id', ondelete='CASCADE'), nullable=True)
    title = db.Column(db.String(150), nullable=False)
    target_role = db.Column(db.String(150), nullable=True)
    total_missing_skills = db.Column(db.Integer, default=0)
    total_modules = db.Column(db.Integer, default=0)
    completed_modules = db.Column(db.Integer, default=0)
    estimated_total_hours = db.Column(db.Integer, default=0)
    estimated_remaining_hours = db.Column(db.Integer, default=0)
    completion_percentage = db.Column(db.Numeric(5, 2), default=0.0)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    modules = db.relationship('RoadmapModule', backref='roadmap', cascade='all, delete-orphan', order_by='RoadmapModule.module_order')
    internship = db.relationship('Internship', backref='roadmaps', lazy=True)

    # Backward compatibility with Phase 3 test cases
    @property
    def milestones(self):
        return self.modules

    @property
    def total_milestones(self):
        return self.total_modules

    @total_milestones.setter
    def total_milestones(self, val):
        self.total_modules = val

    @property
    def completed_milestones(self):
        return self.completed_modules

    @completed_milestones.setter
    def completed_milestones(self, val):
        self.completed_modules = val

    @property
    def estimated_duration_weeks(self):
        return max(1, (self.estimated_total_hours or 0) // 10) if self.estimated_total_hours else max(1, len(self.modules))

    @property
    def remaining_duration_weeks(self):
        return max(0, (self.estimated_remaining_hours or 0) // 10) if self.estimated_remaining_hours else 0

    def recalculate_progress(self):
        """Recalculates completed modules, remaining hours, and overall progress percentage."""
        total = len(self.modules)
        completed = sum(1 for m in self.modules if m.status == 'Completed')
        in_progress = sum(1 for m in self.modules if m.status == 'In Progress')
        
        self.total_modules = total
        self.completed_modules = completed
        
        # Calculate hours
        total_hrs = sum(m.estimated_duration_hours or 0 for m in self.modules)
        remaining_hrs = sum(
            0 if m.status == 'Completed' else (
                (m.estimated_duration_hours or 0) // 2 if m.status == 'In Progress' else (m.estimated_duration_hours or 0)
            )
            for m in self.modules
        )
        self.estimated_total_hours = total_hrs
        self.estimated_remaining_hours = remaining_hrs

        if total > 0:
            # Weighted progress: completed = 100%, in-progress = 50%
            weighted_units = (completed * 100.0) + (in_progress * 50.0)
            self.completion_percentage = round(weighted_units / (total * 100.0) * 100.0, 1)
        else:
            self.completion_percentage = 0.0

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'internship_id': self.internship_id,
            'internship_title': self.internship.title if self.internship else None,
            'company': self.internship.company if self.internship else None,
            'domain': self.internship.domain if self.internship else None,
            'title': self.title,
            'target_role': self.target_role,
            'total_missing_skills': self.total_missing_skills,
            'total_modules': self.total_modules,
            'completed_modules': self.completed_modules,
            'in_progress_modules': sum(1 for m in self.modules if m.status == 'In Progress'),
            'pending_modules': sum(1 for m in self.modules if m.status == 'Pending'),
            'estimated_total_hours': self.estimated_total_hours,
            'estimated_remaining_hours': self.estimated_remaining_hours,
            'completion_percentage': float(self.completion_percentage) if self.completion_percentage is not None else 0.0,
            'modules': [m.to_dict() for m in self.modules],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<LearningRoadmap {self.title} (User:{self.user_id}, Progress:{self.completion_percentage}%)>"


class RoadmapModule(db.Model):
    __tablename__ = 'roadmap_modules'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    roadmap_id = db.Column(db.Integer, db.ForeignKey('learning_roadmaps.id', ondelete='CASCADE'), nullable=False)
    skill_id = db.Column(db.Integer, db.ForeignKey('skills.id', ondelete='SET NULL'), nullable=True)
    module_order = db.Column(db.Integer, default=1)
    topic_name = db.Column(db.String(150), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    learning_objectives_json = db.Column(db.Text, nullable=True)
    prerequisites = db.Column(db.String(255), nullable=True)
    priority = db.Column(db.String(20), default='High')  # High, Medium, Low
    estimated_duration_hours = db.Column(db.Integer, default=10)
    practical_exercise = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending')  # Pending, In Progress, Completed
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    skill = db.relationship('Skill', lazy=True)
    resources = db.relationship('RoadmapResource', backref='module', cascade='all, delete-orphan')

    # Backward compatibility properties for milestone_name & progress_percentage
    @property
    def milestone_name(self):
        return self.topic_name

    @milestone_name.setter
    def milestone_name(self, val):
        self.topic_name = val
        if not self.skill_name:
            self.skill_name = val

    @property
    def title(self):
        return self.topic_name

    @title.setter
    def title(self, val):
        self.topic_name = val

    @property
    def order_index(self):
        return self.module_order

    @order_index.setter
    def order_index(self, val):
        self.module_order = val

    @property
    def practical_task(self):
        return self.practical_exercise

    @practical_task.setter
    def practical_task(self, val):
        self.practical_exercise = val

    @property
    def is_completed(self):
        return self.status == 'Completed'

    @is_completed.setter
    def is_completed(self, val):
        if val:
            self.status = 'Completed'
        elif self.status == 'Completed':
            self.status = 'Pending'

    @property
    def estimated_duration_weeks(self):
        return max(1, (self.estimated_duration_hours or 10) // 10)

    @property
    def progress_percentage(self):
        if self.status == 'Completed':
            return 100
        elif self.status == 'In Progress':
            return 50
        return 0

    @progress_percentage.setter
    def progress_percentage(self, val):
        if val >= 100:
            self.status = 'Completed'
        elif val > 0:
            self.status = 'In Progress'
        else:
            self.status = 'Pending'

    def set_learning_objectives(self, objectives):
        if isinstance(objectives, list):
            self.learning_objectives_json = json.dumps(objectives)
        else:
            self.learning_objectives_json = json.dumps([str(objectives)])

    def get_learning_objectives(self):
        if not self.learning_objectives_json:
            return []
        try:
            return json.loads(self.learning_objectives_json)
        except Exception:
            return [self.learning_objectives_json]

    def to_dict(self):
        return {
            'id': self.id,
            'roadmap_id': self.roadmap_id,
            'skill_id': self.skill_id,
            'module_order': self.module_order,
            'topic_name': self.topic_name,
            'skill_name': self.skill_name,
            'description': self.description,
            'learning_objectives': self.get_learning_objectives(),
            'prerequisites': self.prerequisites,
            'priority': self.priority,
            'estimated_duration_hours': self.estimated_duration_hours,
            'practical_exercise': self.practical_exercise,
            'status': self.status,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'resources': [r.to_dict() for r in self.resources],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def __repr__(self):
        return f"<RoadmapModule #{self.module_order} {self.topic_name} ({self.status})>"


class RoadmapResource(db.Model):
    __tablename__ = 'roadmap_resources'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    module_id = db.Column(db.Integer, db.ForeignKey('roadmap_modules.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    url = db.Column(db.String(255), nullable=False)
    resource_type = db.Column(db.String(50), default='Documentation')  # Documentation, Tutorial, Interactive Guide
    is_free = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'id': self.id,
            'module_id': self.module_id,
            'title': self.title,
            'url': self.url,
            'resource_type': self.resource_type,
            'is_free': self.is_free
        }

    def __repr__(self):
        return f"<RoadmapResource {self.title} ({self.resource_type})>"


# Alias for backward compatibility
LearningProgress = RoadmapModule
