"""
InternAI - Roadmap Service
Coordinates personalized roadmap generation from Phase 7 skill gaps,
lifecycle state updates (Pending, In Progress, Completed), and MySQL persistence.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
import json

from models import (
    db, User, Skill, Internship, SkillGapAnalysis, 
    LearningRoadmap, RoadmapModule, RoadmapResource, Recommendation
)
from services.skill_gap_service import SkillGapService
from ml.learning_roadmap import LearningRoadmapGenerator

def utc_now():
    return datetime.now(timezone.utc)

VALID_STATUSES = {'Pending', 'In Progress', 'Completed'}

class RoadmapService:
    def __init__(self):
        self.gap_service = SkillGapService()
        self.generator = LearningRoadmapGenerator()

    def generate_and_save_roadmap(
        self,
        user_id: int,
        internship_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Synthesizes student verified proficiencies and Phase 7 skill gaps against the target internship,
        generates prerequisite-ordered curriculum modules, and persists to MySQL.
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        # 1. Resolve target internship
        target_internship = None
        if internship_id:
            target_internship = db.session.get(Internship, internship_id)
            if not target_internship:
                raise ValueError(f"Target internship with ID {internship_id} not found.")
        else:
            # Fall back to top recommendation or first active internship
            top_rec = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).first()
            if top_rec and top_rec.internship:
                target_internship = top_rec.internship
            else:
                target_internship = Internship.query.filter_by(is_active=True).first()

        if not target_internship:
            raise ValueError("No active target internship available to generate a learning roadmap.")

        # 2. Run Phase 7 Skill Gap Analysis to identify missing competencies
        gap_report = self.gap_service.analyze_skill_gap(user_id=user_id, internship_id=target_internship.id)

        # 3. Generate structured curriculum using Prerequisite Engine
        student_data = {
            'user_id': user.id,
            'full_name': user.full_name
        }
        internship_data = target_internship.to_dict()

        roadmap_plan = self.generator.generate_roadmap(student_data, gap_report, internship_data)

        # 4. Check for existing roadmap for this user and internship (Upsert to prevent duplicates)
        existing_roadmap = LearningRoadmap.query.filter_by(
            user_id=user_id,
            internship_id=target_internship.id
        ).first()

        if existing_roadmap:
            roadmap_record = existing_roadmap
            roadmap_record.title = roadmap_plan['roadmap_title']
            roadmap_record.target_role = roadmap_plan['target_role']
            roadmap_record.total_missing_skills = roadmap_plan['total_missing_skills']
            roadmap_record.updated_at = utc_now()
            # Clear previous modules to rebuild cleanly without duplicates
            RoadmapModule.query.filter_by(roadmap_id=roadmap_record.id).delete()
            db.session.flush()
        else:
            roadmap_record = LearningRoadmap(
                user_id=user_id,
                internship_id=target_internship.id,
                title=roadmap_plan['roadmap_title'],
                target_role=roadmap_plan['target_role'],
                total_missing_skills=roadmap_plan['total_missing_skills'],
                created_at=utc_now(),
                updated_at=utc_now()
            )
            db.session.add(roadmap_record)
            db.session.flush()

        # 5. Insert modules & resources
        for mod_data in roadmap_plan['modules']:
            # Find matching Skill ID if exists
            skill_obj = Skill.query.filter(Skill.name.ilike(mod_data['skill_name'])).first()
            skill_id = skill_obj.id if skill_obj else None

            module_record = RoadmapModule(
                roadmap_id=roadmap_record.id,
                skill_id=skill_id,
                module_order=mod_data['module_order'],
                topic_name=mod_data['topic_name'],
                skill_name=mod_data['skill_name'],
                description=mod_data['description'],
                prerequisites=mod_data['prerequisites'],
                priority=mod_data['priority'],
                estimated_duration_hours=mod_data['estimated_duration_hours'],
                practical_exercise=mod_data['practical_exercise'],
                status=mod_data['status'],
                created_at=utc_now(),
                updated_at=utc_now()
            )
            module_record.set_learning_objectives(mod_data['learning_objectives'])
            db.session.add(module_record)
            db.session.flush()

            # Insert credible documentation & tutorial resources
            for res_item in mod_data.get('resources', []):
                resource_record = RoadmapResource(
                    module_id=module_record.id,
                    title=res_item['title'],
                    url=res_item['url'],
                    resource_type=res_item.get('resource_type', 'Official Documentation'),
                    is_free=True
                )
                db.session.add(resource_record)

        # 6. Recalculate progress metrics and commit
        roadmap_record.recalculate_progress()
        db.session.commit()

        return roadmap_record.to_dict()

    def get_user_roadmaps(self, user_id: int) -> List[Dict[str, Any]]:
        """Returns all roadmaps generated by the logged-in user."""
        roadmaps = LearningRoadmap.query.filter_by(user_id=user_id).order_by(LearningRoadmap.updated_at.desc()).all()
        return [r.to_dict() for r in roadmaps]

    def get_roadmap_by_id(self, user_id: int, roadmap_id: int) -> Dict[str, Any]:
        """Returns a single roadmap with ownership verification."""
        roadmap = db.session.get(LearningRoadmap, roadmap_id)
        if not roadmap:
            raise ValueError(f"Roadmap with ID {roadmap_id} not found.")

        if roadmap.user_id != user_id:
            raise PermissionError("Access denied. You do not own this roadmap.")

        return roadmap.to_dict()

    def update_module_status(
        self,
        user_id: int,
        module_id: int,
        status: str
    ) -> Dict[str, Any]:
        """
        Updates a module's progress status (Pending, In Progress, Completed),
        recalculates roadmap completion, and persists to MySQL.
        """
        formatted_status = status.strip().title()
        if formatted_status not in VALID_STATUSES:
            # Map common variations
            if formatted_status.lower() in ['ongoing', 'in-progress', 'in_progress', 'active']:
                formatted_status = 'In Progress'
            elif formatted_status.lower() in ['complete', 'done', 'finished']:
                formatted_status = 'Completed'
            else:
                raise ValueError(f"Invalid status '{status}'. Must be one of: Pending, In Progress, Completed.")

        module = db.session.get(RoadmapModule, module_id)
        if not module:
            raise ValueError(f"Roadmap module with ID {module_id} not found.")

        # Ownership check
        if module.roadmap.user_id != user_id:
            raise PermissionError("Access denied. You do not own this roadmap.")

        module.status = formatted_status
        if formatted_status == 'Completed':
            module.completed_at = utc_now()
        else:
            module.completed_at = None

        module.updated_at = utc_now()

        # Recalculate parent roadmap totals
        module.roadmap.recalculate_progress()
        module.roadmap.updated_at = utc_now()

        db.session.commit()

        return {
            'module': module.to_dict(),
            'roadmap': module.roadmap.to_dict()
        }

    def delete_roadmap(self, user_id: int, roadmap_id: int) -> bool:
        """Deletes a learning roadmap with user ownership validation."""
        roadmap = db.session.get(LearningRoadmap, roadmap_id)
        if not roadmap:
            raise ValueError(f"Roadmap with ID {roadmap_id} not found.")

        if roadmap.user_id != user_id:
            raise PermissionError("Access denied. You do not own this roadmap.")

        db.session.delete(roadmap)
        db.session.commit()
        return True
