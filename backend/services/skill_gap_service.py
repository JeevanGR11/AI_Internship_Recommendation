"""
InternAI - Skill Gap Service
Orchestrates verified skill comparisons, database persistence in skill_gap_analysis,
and analytical summary metrics across active internships.
"""

from typing import List, Dict, Any, Optional
from collections import Counter
from datetime import datetime, timezone
import json

from models import db, User, StudentSkill, Internship, InternshipSkill, SkillGapAnalysis, Recommendation, Skill
from ml.skill_gap_analyzer import SkillGapAnalyzer

def utc_now():
    return datetime.now(timezone.utc)

class SkillGapService:
    def __init__(self):
        self.analyzer = SkillGapAnalyzer()

    def _get_skill_frequencies_across_internships(self) -> Dict[str, int]:
        """Calculates frequency of each skill across all active internships."""
        freq_counter = Counter()
        all_links = InternshipSkill.query.all()
        for link in all_links:
            if link.skill and link.internship and link.internship.is_active:
                freq_counter[link.skill.name.strip().lower()] += 1
        return dict(freq_counter)

    def get_available_internships(self, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Returns all active internships formatted with skill counts for the UI selector.
        """
        internships = Internship.query.filter_by(is_active=True).order_by(Internship.title.asc()).all()
        results = []
        for item in internships:
            req_count = len([link for link in item.required_skills if link.is_mandatory])
            pref_count = len([link for link in item.required_skills if not link.is_mandatory])
            results.append({
                'id': item.id,
                'title': item.title,
                'company': item.company,
                'location': item.location,
                'domain': item.domain,
                'internship_type': item.internship_type,
                'stipend': item.stipend,
                'required_skills_count': req_count,
                'preferred_skills_count': pref_count,
                'total_skills_count': req_count + pref_count
            })
        return results

    def analyze_skill_gap(self, user_id: int, internship_id: int) -> Dict[str, Any]:
        """
        Executes ML skill gap analysis for a student against a specific internship,
        persists the result into the skill_gap_analysis MySQL table, and returns the full report.
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        internship = db.session.get(Internship, internship_id)
        if not internship:
            raise ValueError(f"Internship with ID {internship_id} not found.")

        # 1. Gather verified student skills only
        student_skills = []
        for ss in user.skills:
            if ss.skill:
                student_skills.append({
                    'name': ss.skill.name,
                    'category': ss.skill.category,
                    'proficiency': ss.proficiency or 'intermediate',
                    'source': ss.source
                })

        profile_target = user.profile.target_role if user.profile else ''
        student_data = {
            'user_id': user.id,
            'full_name': user.full_name,
            'skills': student_skills,
            'target_role': profile_target,
            'domain': user.department or ''
        }

        # 2. Gather internship requirements
        req_skills = []
        pref_skills = []
        for link in internship.required_skills:
            if link.skill:
                skill_info = {
                    'name': link.skill.name,
                    'category': link.skill.category,
                    'expected_level': 'intermediate',
                    'is_mandatory': link.is_mandatory
                }
                if link.is_mandatory:
                    req_skills.append(skill_info)
                else:
                    pref_skills.append(skill_info)

        internship_data = {
            'id': internship.id,
            'title': internship.title,
            'company': internship.company,
            'domain': internship.domain,
            'required_skills': req_skills,
            'preferred_skills': pref_skills
        }

        # Frequency mapping across market
        skill_frequencies = self._get_skill_frequencies_across_internships()

        # 3. Generate ML Gap Report
        report = self.analyzer.generate_gap_report(
            student_data=student_data,
            internship_data=internship_data,
            skill_frequencies=skill_frequencies
        )

        # 4. Persist to skill_gap_analysis table
        cov_pct = report['readiness_percentage']
        req_cov_pct = report['required_coverage_percentage']
        pref_cov_pct = report['preferred_coverage_percentage']
        existing_skills_data = report['matched_skills']
        missing_skills_data = report['missing_skills']
        missing_req_data = report['missing_required']
        missing_pref_data = report['missing_preferred']

        record = SkillGapAnalysis.query.filter_by(
            user_id=user_id,
            internship_id=internship_id
        ).first()

        if record:
            record.coverage_percentage = cov_pct
            record.required_coverage_percentage = req_cov_pct
            record.preferred_coverage_percentage = pref_cov_pct
            record.set_skills(
                existing_skills=existing_skills_data,
                missing_skills=missing_skills_data,
                missing_required=missing_req_data,
                missing_preferred=missing_pref_data
            )
            record.analyzed_at = utc_now()
        else:
            record = SkillGapAnalysis(
                user_id=user_id,
                internship_id=internship_id,
                coverage_percentage=cov_pct,
                required_coverage_percentage=req_cov_pct,
                preferred_coverage_percentage=pref_cov_pct
            )
            record.set_skills(
                existing_skills=existing_skills_data,
                missing_skills=missing_skills_data,
                missing_required=missing_req_data,
                missing_preferred=missing_pref_data
            )
            db.session.add(record)

        db.session.commit()

        report['record_id'] = record.id
        report['analyzed_at'] = record.analyzed_at.isoformat() if record.analyzed_at else None

        return report

    def get_skill_gap_overview(self, user_id: int) -> Dict[str, Any]:
        """
        Calculates aggregate candidate skill gap overview across active opportunities:
        - Total required skills across roles
        - Matched skills count
        - Missing skills count
        - Average skill coverage percentage
        - Recently analyzed internships
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        history = self.get_analysis_history(user_id)
        user_skills_count = len(user.skills)

        if not history:
            # Analyze against top recommendation or first active internship
            first_internship = Internship.query.filter_by(is_active=True).first()
            if first_internship:
                self.analyze_skill_gap(user_id, first_internship.id)
                history = self.get_analysis_history(user_id)

        if not history:
            return {
                'total_required_skills': 0,
                'matched_skills_count': user_skills_count,
                'missing_skills_count': 0,
                'skill_coverage_percentage': 0.0,
                'overall_coverage': 'Not Available',
                'recent_analyses': []
            }

        primary = history[0]
        total_req = len(primary.get('matched_skills', [])) + len(primary.get('missing_required_skills', []))
        matched_cnt = len(primary.get('matched_skills', []))
        missing_cnt = len(primary.get('missing_skills', []))
        cov_pct = primary.get('coverage_percentage', 0.0)

        # Average across all analyzed roles
        avg_cov = round(sum(h.get('coverage_percentage', 0.0) for h in history) / len(history), 1)

        return {
            'total_required_skills': total_req,
            'matched_skills_count': matched_cnt,
            'missing_skills_count': missing_cnt,
            'skill_coverage_percentage': cov_pct,
            'average_coverage_percentage': avg_cov,
            'overall_coverage': f"{cov_pct}%",
            'recent_analyses': history[:5]
        }

    def get_analysis_history(self, user_id: int) -> List[Dict[str, Any]]:
        """Returns past skill gap analysis records for the logged-in student."""
        records = SkillGapAnalysis.query.filter_by(user_id=user_id).order_by(SkillGapAnalysis.analyzed_at.desc()).all()
        return [r.to_dict() for r in records]

    def get_priority_skills(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Gathers candidate missing skills across recent targets and categorizes into High, Medium, Low priority.
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        # Aggregate missing skills from history or analyze first active internship
        history = self.get_analysis_history(user_id)
        if not history:
            first_internship = Internship.query.filter_by(is_active=True).first()
            if first_internship:
                self.analyze_skill_gap(user_id, first_internship.id)
                history = self.get_analysis_history(user_id)

        if not history:
            return []

        # Gather missing skills from the latest evaluation
        latest_rep = self.analyze_skill_gap(user_id, history[0]['internship_id'])
        return latest_rep.get('prioritized_gaps', [])

    def get_printable_report(self, user_id: int, internship_id: int) -> Dict[str, Any]:
        """
        Generates full printable report structure with student academic meta and detailed gaps.
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        rep = self.analyze_skill_gap(user_id, internship_id)

        return {
            'student_name': user.full_name,
            'email': user.email,
            'college': user.college,
            'degree': user.degree,
            'department': user.department,
            'report': rep,
            'generated_at': utc_now().strftime('%B %d, %Y - %H:%M UTC')
        }

    def get_skill_gap_summary(self, user_id: int) -> Dict[str, Any]:
        """
        Computes aggregate readiness across recommended internships.
        """
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"User with ID {user_id} not found.")

        recs = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).limit(5).all()
        target_internships = []
        if recs:
            for r in recs:
                if r.internship and r.internship.is_active:
                    target_internships.append(r.internship)

        if not target_internships:
            target_internships = Internship.query.filter_by(is_active=True).limit(5).all()

        if not target_internships:
            return {
                'average_readiness': 0.0,
                'total_analyzed': 0,
                'top_skill_gaps': [],
                'readiness_distribution': {'Ready': 0, 'Needs Preparation': 0, 'Significant Gap': 0},
                'summary_text': 'No active internships found for skill gap analysis.'
            }

        total_readiness = 0.0
        missing_skill_counter = Counter()
        status_distribution = {'Ready': 0, 'Needs Preparation': 0, 'Significant Gap': 0}
        analyzed_items = []

        for intern in target_internships:
            rep = self.analyze_skill_gap(user_id, intern.id)
            analyzed_items.append(rep)
            total_readiness += rep['readiness_percentage']
            status_tag = rep['readiness_status']
            if status_tag in status_distribution:
                status_distribution[status_tag] += 1
            else:
                status_distribution['Needs Preparation'] += 1

            for mg in rep.get('missing_required', []):
                missing_skill_counter[mg['name']] += 2
            for mp in rep.get('missing_preferred', []):
                missing_skill_counter[mp['name']] += 1

        avg_readiness = round(total_readiness / len(target_internships), 1)

        top_gaps = []
        for s_name, freq in missing_skill_counter.most_common(5):
            top_gaps.append({
                'skill_name': s_name,
                'impact_score': freq,
                'priority': 'High' if freq >= 2 else 'Medium'
            })

        return {
            'average_readiness': avg_readiness,
            'total_analyzed': len(target_internships),
            'top_skill_gaps': top_gaps,
            'readiness_distribution': status_distribution,
            'primary_internship': analyzed_items[0] if analyzed_items else None,
            'summary_text': f"Analyzed against {len(target_internships)} target opportunities with average readiness of {avg_readiness}%."
        }
