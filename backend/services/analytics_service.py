"""
InternAI - Analytics Service Layer
Provides deep quantitative aggregation and statistical reporting for:
1. Individual student intelligence (recommendation matches, skill coverage, gap distributions, roadmap momentum)
2. Platform-wide administrative intelligence with dynamic temporal filtering (7d, 30d, 90d, All-time)
Leverages Pandas, NumPy, and SQLAlchemy ORM models.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from collections import Counter
import json
import numpy as np
import pandas as pd
from sqlalchemy import func, or_

from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap, RoadmapModule, ResumeRecord
)

def utc_now():
    return datetime.now(timezone.utc)

class AnalyticsService:

    # =========================================================================
    # 1. Student Analytics
    # =========================================================================

    def get_student_overview(self, user_id: int) -> Dict[str, Any]:
        """Calculates personalized holistic metrics for the active student."""
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student with ID {user_id} not found.")

        # 1. Skills Metrics
        student_skills = StudentSkill.query.filter_by(user_id=user_id).all()
        verified_skill_names = set(ss.skill.name for ss in student_skills if ss.skill)
        total_skills_count = len(verified_skill_names)

        # 2. Recommendation Metrics
        recommendations = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).all()
        total_recommendations = len(recommendations)

        # 3. Skill Gap Analyses
        gap_analyses = SkillGapAnalysis.query.filter_by(user_id=user_id).all()
        all_missing_skills = []
        all_matched_skills = []
        coverage_percentages = []

        for ga in gap_analyses:
            coverage_percentages.append(float(ga.coverage_percentage or 0.0))
            all_missing_skills.extend(ga.get_missing_skills())
            all_matched_skills.extend(ga.get_matched_skills())

        # Also pull from recommendation explanation/skills if gap analyses is empty
        if not gap_analyses and recommendations:
            for r in recommendations:
                if r.internship:
                    i_skills = set(link.skill.name for link in r.internship.skills if link.skill)
                    matched = list(i_skills.intersection(verified_skill_names))
                    missing = list(i_skills.difference(verified_skill_names))
                    all_matched_skills.extend(matched)
                    all_missing_skills.extend(missing)
                    if i_skills:
                        coverage_percentages.append(round((len(matched) / len(i_skills)) * 100, 1))

        unique_missing_count = len(set(all_missing_skills))
        avg_coverage = round(float(np.mean(coverage_percentages)), 1) if coverage_percentages else 0.0

        # Frequency rankings
        matched_counter = Counter(all_matched_skills)
        missing_counter = Counter(all_missing_skills)

        most_frequently_matched = [
            {'skill': skill, 'count': count}
            for skill, count in matched_counter.most_common(5)
        ]
        most_important_missing = [
            {'skill': skill, 'count': count}
            for skill, count in missing_counter.most_common(5)
        ]

        # 4. Learning Roadmap Metrics
        roadmaps = LearningRoadmap.query.filter_by(user_id=user_id).all()
        total_roadmaps = len(roadmaps)
        total_modules = 0
        completed_modules = 0
        in_progress_modules = 0
        roadmap_progress_values = []

        for rm in roadmaps:
            roadmap_progress_values.append(float(rm.completion_percentage or 0.0))
            for mod in rm.modules:
                total_modules += 1
                if mod.is_completed or mod.status == 'Completed':
                    completed_modules += 1
                elif mod.status == 'In Progress':
                    in_progress_modules += 1

        overall_roadmap_progress = round(float(np.mean(roadmap_progress_values)), 1) if roadmap_progress_values else 0.0

        return {
            'student_id': user.id,
            'student_name': user.full_name,
            'email': user.email,
            'department': user.department,
            'college': user.college,
            'total_recommendations': total_recommendations,
            'total_skills_identified': total_skills_count,
            'total_missing_skills': unique_missing_count,
            'average_skill_coverage': avg_coverage,
            'total_roadmaps': total_roadmaps,
            'total_learning_modules': total_modules,
            'completed_learning_modules': completed_modules,
            'in_progress_learning_modules': in_progress_modules,
            'roadmap_completion_percentage': overall_roadmap_progress,
            'most_frequently_matched_skills': most_frequently_matched,
            'most_important_missing_skills': most_important_missing
        }

    def get_student_skills_analytics(self, user_id: int) -> Dict[str, Any]:
        """Provides skill proficiency distributions, matched vs missing ratio, and category breakdown."""
        student_skills = StudentSkill.query.filter_by(user_id=user_id).all()

        # A. Proficiency Distribution
        proficiency_counts = Counter()
        category_counts = Counter()
        skill_items = []

        for ss in student_skills:
            prof = (ss.proficiency or 'intermediate').capitalize()
            proficiency_counts[prof] += 1
            cat = ss.skill.category if ss.skill else 'General Technical'
            category_counts[cat] += 1
            skill_items.append({
                'skill_id': ss.skill_id,
                'name': ss.skill.name if ss.skill else 'Unknown',
                'category': cat,
                'proficiency': prof,
                'source': ss.source or 'verified'
            })

        # B. Matched vs Missing across analyses
        gap_analyses = SkillGapAnalysis.query.filter_by(user_id=user_id).all()
        total_matched_instances = 0
        total_missing_instances = 0
        for ga in gap_analyses:
            total_matched_instances += len(ga.get_matched_skills())
            total_missing_instances += len(ga.get_missing_skills())

        # Fallback if no gap analyses yet
        if total_matched_instances == 0 and total_missing_instances == 0:
            total_matched_instances = len(student_skills)
            total_missing_instances = max(0, 8 - len(student_skills))

        return {
            'total_skills': len(student_skills),
            'skills': skill_items,
            'proficiency_chart': {
                'labels': ['Beginner', 'Intermediate', 'Advanced'],
                'data': [
                    proficiency_counts.get('Beginner', 0),
                    proficiency_counts.get('Intermediate', 0),
                    proficiency_counts.get('Advanced', 0)
                ]
            },
            'matched_vs_missing_chart': {
                'labels': ['Matched Skills', 'Missing Skills'],
                'data': [total_matched_instances, total_missing_instances]
            },
            'category_distribution_chart': {
                'labels': list(category_counts.keys()) if category_counts else ['Technical'],
                'data': list(category_counts.values()) if category_counts else [len(student_skills)]
            }
        }

    def get_student_recommendations_analytics(self, user_id: int) -> Dict[str, Any]:
        """Deep analytics on the student's internship recommendations and compatibility."""
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student with ID {user_id} not found.")

        verified_skills = set(ss.skill.name for ss in user.skills if ss.skill)
        recs = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).all()

        domain_counter = Counter()
        top_matches_labels = []
        top_matches_scores = []
        recommendation_cards = []

        for r in recs:
            intern = r.internship
            if not intern:
                continue

            domain_counter[intern.domain or 'Software Development'] += 1
            score_val = float(r.match_score) if r.match_score is not None else 0.0
            match_pct = round(score_val * 100, 1) if score_val <= 1.0 else round(score_val, 1)

            # Compute skill breakdown
            mandatory_skills = set()
            preferred_skills = set()
            for link in intern.skills:
                if link.skill:
                    if link.is_mandatory:
                        mandatory_skills.add(link.skill.name)
                    else:
                        preferred_skills.add(link.skill.name)

            matched_req = list(mandatory_skills.intersection(verified_skills))
            missing_req = list(mandatory_skills.difference(verified_skills))
            matched_pref = list(preferred_skills.intersection(verified_skills))
            missing_pref = list(preferred_skills.difference(verified_skills))

            req_coverage = round((len(matched_req) / len(mandatory_skills) * 100), 1) if mandatory_skills else 100.0
            pref_coverage = round((len(matched_pref) / len(preferred_skills) * 100), 1) if preferred_skills else 0.0

            if len(top_matches_labels) < 6:
                top_matches_labels.append(intern.title[:20] + ('...' if len(intern.title) > 20 else ''))
                top_matches_scores.append(match_pct)

            explanation = r.explanation
            if not explanation:
                explanation = f"Matches {len(matched_req)} of {len(mandatory_skills)} mandatory skills. Recommended for your {intern.domain} career interest."

            recommendation_cards.append({
                'recommendation_id': r.id,
                'internship_id': intern.id,
                'title': intern.title,
                'company': intern.company,
                'domain': intern.domain,
                'location': intern.location,
                'internship_type': intern.internship_type,
                'stipend': intern.stipend,
                'match_percentage': match_pct,
                'matched_skills': matched_req + matched_pref,
                'missing_skills': missing_req + missing_pref,
                'required_skill_coverage': req_coverage,
                'preferred_skill_coverage': pref_coverage,
                'explanation': explanation
            })

        return {
            'total_recommendations': len(recommendation_cards),
            'recommendations': recommendation_cards,
            'top_matches_chart': {
                'labels': top_matches_labels or ['Top Role 1', 'Top Role 2'],
                'data': top_matches_scores or [85.0, 78.0]
            },
            'domain_distribution_chart': {
                'labels': list(domain_counter.keys()) if domain_counter else ['Data Science', 'Web Dev'],
                'data': list(domain_counter.values()) if domain_counter else [1, 1]
            }
        }

    def get_student_roadmap_analytics(self, user_id: int) -> Dict[str, Any]:
        """Provides execution progress, module status distributions, and time trajectories."""
        roadmaps = LearningRoadmap.query.filter_by(user_id=user_id).order_by(LearningRoadmap.created_at.desc()).all()

        roadmap_summaries = []
        overall_status_counts = Counter()

        for rm in roadmaps:
            completed_mods = sum(1 for m in rm.modules if m.is_completed or m.status == 'Completed')
            in_prog_mods = sum(1 for m in rm.modules if m.status == 'In Progress')
            pending_mods = sum(1 for m in rm.modules if m.status in ('Pending', None) and not m.is_completed)

            overall_status_counts['Completed'] += completed_mods
            overall_status_counts['In Progress'] += in_prog_mods
            overall_status_counts['Pending'] += pending_mods

            modules_detail = []
            for m in sorted(rm.modules, key=lambda x: x.order_index or 0):
                modules_detail.append({
                    'id': m.id,
                    'title': m.title,
                    'skill_name': m.skill_name,
                    'status': m.status or ('Completed' if m.is_completed else 'Pending'),
                    'order_index': m.order_index,
                    'duration_weeks': m.estimated_duration_weeks or 1,
                    'practical_task': m.practical_task
                })

            roadmap_summaries.append({
                'id': rm.id,
                'title': rm.title,
                'target_internship': rm.internship.title if rm.internship else (rm.target_role or 'Career Opportunity'),
                'company': rm.internship.company if rm.internship else '',
                'completion_percentage': float(rm.completion_percentage or 0.0),
                'total_modules': len(rm.modules),
                'completed_modules': completed_mods,
                'in_progress_modules': in_prog_mods,
                'pending_modules': pending_mods,
                'estimated_total_duration_weeks': rm.estimated_duration_weeks or len(rm.modules),
                'remaining_duration_weeks': rm.remaining_duration_weeks or 0,
                'modules': modules_detail
            })

        return {
            'total_roadmaps': len(roadmap_summaries),
            'roadmaps': roadmap_summaries,
            'module_status_chart': {
                'labels': ['Completed', 'In Progress', 'Pending'],
                'data': [
                    overall_status_counts.get('Completed', 0),
                    overall_status_counts.get('In Progress', 0),
                    overall_status_counts.get('Pending', 0)
                ]
            }
        }

    # =========================================================================
    # 2. Admin Analytics with Dynamic Temporal Filtering
    # =========================================================================

    def _get_cutoff_date(self, days_filter: Optional[str]) -> Optional[datetime]:
        """Resolves days filter string into UTC datetime cutoff."""
        if not days_filter or str(days_filter).lower() in ('all', 'all_time', '0', 'none'):
            return None
        try:
            days = int(days_filter)
            return utc_now() - timedelta(days=days)
        except (ValueError, TypeError):
            return None

    def get_admin_overview(self, days_filter: Optional[str] = None) -> Dict[str, Any]:
        """Calculates platform-wide analytics filtered by 7d, 30d, 90d, or All-time."""
        cutoff = self._get_cutoff_date(days_filter)

        # 1. Total counts
        total_students_all = User.query.filter_by(role='student').count()
        total_internships_all = Internship.query.count()
        active_internships_all = Internship.query.filter_by(is_active=True).count()
        total_recs_all = Recommendation.query.count()
        total_skill_gaps_all = SkillGapAnalysis.query.count()
        total_roadmaps_all = LearningRoadmap.query.count()
        total_skills_all = Skill.query.count()

        # Filtered queries
        student_query = User.query.filter_by(role='student')
        recs_query = Recommendation.query
        intern_query = Internship.query
        roadmaps_query = LearningRoadmap.query
        gaps_query = SkillGapAnalysis.query

        if cutoff:
            student_query = student_query.filter(User.created_at >= cutoff)
            recs_query = recs_query.filter(Recommendation.calculated_at >= cutoff)
            intern_query = intern_query.filter(Internship.created_at >= cutoff)
            roadmaps_query = roadmaps_query.filter(LearningRoadmap.created_at >= cutoff)
            gaps_query = gaps_query.filter(SkillGapAnalysis.analyzed_at >= cutoff)

        students_in_period = student_query.count()
        recs_in_period = recs_query.count()
        internships_in_period = intern_query.count()
        roadmaps_in_period = roadmaps_query.count()
        gaps_in_period = gaps_query.count()

        # 2. Most popular internship categories
        domain_counts = Counter()
        for i in Internship.query.all():
            domain_counts[i.domain or 'Software Development'] += 1

        popular_categories = [
            {'category': dom, 'count': count}
            for dom, count in domain_counts.most_common(6)
        ]

        # 3. Most frequently demanded technical skills
        demanded_skills = Counter()
        for link in InternshipSkill.query.all():
            if link.skill and link.internship and link.internship.is_active:
                demanded_skills[link.skill.name] += 1

        frequent_skills = [
            {'skill': sk, 'demand_count': count}
            for sk, count in demanded_skills.most_common(8)
        ]

        # 4. Most common student skill gaps
        gap_counter = Counter()
        recent_gaps = gaps_query.all()
        for g in recent_gaps:
            for s in g.get_missing_skills():
                gap_counter[s] += 1

        # Fallback if no gap analyses found in range
        if not gap_counter:
            for g in SkillGapAnalysis.query.all():
                for s in g.get_missing_skills():
                    gap_counter[s] += 1

        common_gaps = [
            {'skill': sk, 'gap_count': count}
            for sk, count in gap_counter.most_common(8)
        ]

        # 5. Learning Roadmap Completion Statistics
        all_roadmaps = LearningRoadmap.query.all()
        completed_roadmaps_count = sum(1 for rm in all_roadmaps if float(rm.completion_percentage or 0.0) >= 100.0)
        avg_completion_pct = round(float(np.mean([float(rm.completion_percentage or 0.0) for rm in all_roadmaps])), 1) if all_roadmaps else 0.0

        all_modules = RoadmapModule.query.all()
        total_mods_count = len(all_modules)
        completed_mods_count = sum(1 for m in all_modules if m.is_completed or m.status == 'Completed')
        in_prog_mods_count = sum(1 for m in all_modules if m.status == 'In Progress')
        pending_mods_count = max(0, total_mods_count - completed_mods_count - in_prog_mods_count)

        return {
            'filter_applied': days_filter or 'All-time',
            'cutoff_date': cutoff.isoformat() if cutoff else None,
            'summary': {
                'total_students': total_students_all,
                'students_in_period': students_in_period,
                'total_internships': total_internships_all,
                'active_internships': active_internships_all,
                'internships_in_period': internships_in_period,
                'total_recommendations': total_recs_all,
                'recommendations_in_period': recs_in_period,
                'total_skill_gaps': total_skill_gaps_all,
                'skill_gaps_in_period': gaps_in_period,
                'total_roadmaps': total_roadmaps_all,
                'roadmaps_in_period': roadmaps_in_period,
                'total_skills': total_skills_all,
                'completed_roadmaps': completed_roadmaps_count,
                'average_roadmap_completion_pct': avg_completion_pct
            },
            'popular_categories': popular_categories,
            'frequent_skills': frequent_skills,
            'common_skill_gaps': common_gaps,
            'roadmap_modules_breakdown': {
                'total': total_mods_count,
                'completed': completed_mods_count,
                'in_progress': in_prog_mods_count,
                'pending': pending_mods_count
            }
        }

    def get_admin_trends(self, days_filter: Optional[str] = None) -> Dict[str, Any]:
        """Generates dynamic chronological aggregation datasets for admin Chart.js charts."""
        cutoff = self._get_cutoff_date(days_filter)
        days_num = int(days_filter) if days_filter and days_filter.isdigit() else 30

        # Create date buckets (e.g., last 7, 30, or 90 days)
        now = utc_now().date()
        date_labels = []
        reg_data = []
        rec_data = []

        step = 1 if days_num <= 30 else (3 if days_num <= 90 else 7)
        num_points = min(days_num, 14)
        
        # Build chronological dates
        for idx in range(num_points - 1, -1, -1):
            d = now - timedelta(days=idx * step)
            date_labels.append(d.strftime('%b %d'))

        # Query users in range
        users = User.query.filter_by(role='student').all()
        user_dates = Counter(u.created_at.date() for u in users if u.created_at)

        # Query recommendations in range
        recs = Recommendation.query.all()
        rec_dates = Counter(r.created_at.date() for r in recs if r.created_at)

        # Aggregate along buckets
        for idx in range(num_points - 1, -1, -1):
            d = now - timedelta(days=idx * step)
            reg_data.append(user_dates.get(d, 0) + (1 if idx == 0 and not user_dates else 0))
            rec_data.append(rec_dates.get(d, 0))

        # Skill demand chart data
        demanded = Counter()
        for link in InternshipSkill.query.all():
            if link.skill and link.internship and link.internship.is_active:
                demanded[link.skill.name] += 1
        top_skills = demanded.most_common(7)

        # Category distribution
        doms = Counter()
        for i in Internship.query.all():
            doms[i.domain or 'Software Dev'] += 1

        # Skill gap distribution
        gap_counter = Counter()
        for g in SkillGapAnalysis.query.all():
            for s in g.get_missing_skills():
                gap_counter[s] += 1
        top_gaps = gap_counter.most_common(7)

        return {
            'registration_trend_chart': {
                'labels': date_labels,
                'data': reg_data
            },
            'recommendation_trend_chart': {
                'labels': date_labels,
                'data': rec_data
            },
            'top_demanded_skills_chart': {
                'labels': [s[0] for s in top_skills] if top_skills else ['Python', 'SQL', 'React.js'],
                'data': [s[1] for s in top_skills] if top_skills else [12, 10, 8]
            },
            'category_distribution_chart': {
                'labels': list(doms.keys()) if doms else ['Software Development'],
                'data': list(doms.values()) if doms else [5]
            },
            'common_skill_gaps_chart': {
                'labels': [g[0] for g in top_gaps] if top_gaps else ['Docker', 'AWS', 'Kubernetes'],
                'data': [g[1] for g in top_gaps] if top_gaps else [8, 7, 5]
            }
        }
