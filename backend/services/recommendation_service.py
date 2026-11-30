"""
InternAI - Recommendation Service
Bridges Flask controller layer with Machine Learning recommendation engine and MySQL persistence.
"""

from typing import List, Dict, Any, Optional
from models import db, User, StudentProfile, Internship, Recommendation
from ml.recommendation_engine import RecommendationEngine

class RecommendationService:
    def __init__(self):
        self.engine = RecommendationEngine()

    def generate_and_save_recommendations(self, user_id: int, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Gathers student skills and active internships, computes ML match scores,
        persists recommendations in MySQL, and returns ranked results.
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        # 1. Collect student skills
        student_skills = [ss.skill.name for ss in user.skills if ss.skill]

        # 2. Collect profile info
        profile_dict = user.profile.to_dict() if user.profile else {}
        profile_dict['department'] = user.department or user.college or ''
        profile_dict['degree'] = user.degree or ''

        # 3. Collect active internships from database
        active_internships = Internship.query.filter_by(is_active=True).all()
        internships_data = [item.to_dict() for item in active_internships]

        if not internships_data:
            return []

        # 4. Generate ML recommendations
        ranked_results = self.engine.generate_recommendations(
            student_skills=student_skills,
            student_profile=profile_dict,
            internships=internships_data,
            filters=filters
        )

        # 5. Persist recommendations to MySQL (Upsert logic to avoid duplicates)
        for item in ranked_results:
            internship_id = item['internship_id']
            match_score = item['final_match_score']
            sim_score = item['similarity_score']
            matched_skills = item['matched_skills']
            missing_skills = item['missing_skills']
            explanation = item['explanation']

            rec_record = Recommendation.query.filter_by(
                user_id=user_id,
                internship_id=internship_id
            ).first()

            if rec_record:
                rec_record.match_score = match_score
                rec_record.similarity_score = sim_score
                rec_record.set_skills(matched_skills, missing_skills)
                rec_record.explanation = explanation
            else:
                new_rec = Recommendation(
                    user_id=user_id,
                    internship_id=internship_id,
                    match_score=match_score,
                    similarity_score=sim_score,
                    explanation=explanation
                )
                new_rec.set_skills(matched_skills, missing_skills)
                db.session.add(new_rec)

        db.session.commit()
        return ranked_results

    def get_user_recommendations(self, user_id: int, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Fetches persisted recommendations from database.
        If none exist yet, automatically triggers generation.
        """
        existing = Recommendation.query.filter_by(user_id=user_id).all()
        if not existing:
            return self.generate_and_save_recommendations(user_id, filters)

        # Convert to serialized format
        results = [rec.to_dict() for rec in existing if rec.internship and rec.internship.is_active]

        # Apply in-memory ranking and filtering
        filters = filters or {}
        q = filters.get('search_query', '').lower()
        domain = filters.get('domain', '').lower()
        location = filters.get('location', '').lower()
        itype = filters.get('type', '').lower()

        filtered = []
        for r in results:
            internship = r.get('internship', {})
            
            if domain and domain != 'all' and domain not in internship.get('domain', '').lower():
                continue
            if location and location != 'all' and location not in internship.get('location', '').lower():
                continue
            if itype and itype != 'all' and itype not in internship.get('internship_type', '').lower():
                continue
            if q:
                match_text = f"{internship.get('title', '')} {internship.get('company', '')} {' '.join(internship.get('required_skills', []))}".lower()
                if q not in match_text:
                    continue

            filtered.append(r)

        # Sort by match score descending
        filtered.sort(key=lambda x: x.get('match_score', 0.0), reverse=True)
        return filtered

    def get_recommendation_by_id(self, user_id: int, rec_id: int) -> Optional[Dict[str, Any]]:
        rec = Recommendation.query.filter_by(user_id=user_id, id=rec_id).first()
        if not rec:
            # Check by internship_id
            rec = Recommendation.query.filter_by(user_id=user_id, internship_id=rec_id).first()
        return rec.to_dict() if rec else None

    def get_available_filters(self) -> Dict[str, List[str]]:
        """Returns unique categories and locations present in current database."""
        internships = Internship.query.filter_by(is_active=True).all()
        domains = sorted(list({i.domain for i in internships if i.domain}))
        locations = sorted(list({i.location for i in internships if i.location}))
        types = sorted(list({i.internship_type for i in internships if i.internship_type}))

        return {
            'domains': domains,
            'locations': locations,
            'types': types,
            'total_active': len(internships)
        }

    def clear_user_recommendations(self, user_id: int) -> int:
        deleted = Recommendation.query.filter_by(user_id=user_id).delete()
        db.session.commit()
        return deleted
