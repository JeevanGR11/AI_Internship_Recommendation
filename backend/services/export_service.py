"""
InternAI - CSV Data Export Service
Generates RFC 4180 compliant CSV streams with Excel UTF-8 BOM encoding for:
Student Data:
1. Internship Recommendations CSV
2. Skill Gap Analyses CSV
3. Learning Roadmap Progress CSV

Administrator Data:
4. Safe Student Account Directory CSV (Excludes passwords/hashes/tokens)
5. Comprehensive Internship Listings CSV
"""

import io
import csv
from datetime import datetime
from typing import Optional

from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap, RoadmapModule
)

class ExportService:

    # =========================================================================
    # 1. Student CSV Exports
    # =========================================================================

    def export_student_recommendations_csv(self, user_id: int) -> str:
        """Exports recommendations computed for the logged-in student."""
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        verified_skills = set(ss.skill.name for ss in user.skills if ss.skill)
        recs = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).all()

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        writer.writerow([
            'Rank',
            'Internship Title',
            'Company',
            'Domain',
            'Location',
            'Work Mode',
            'Stipend',
            'Match Score (%)',
            'Matched Skills',
            'Missing Skills',
            'Recommendation Explanation',
            'Generated Date'
        ])

        for idx, r in enumerate(recs, start=1):
            intern = r.internship
            if not intern:
                continue

            mandatory_skills = set(l.skill.name for l in intern.skills if l.skill and l.is_mandatory)
            preferred_skills = set(l.skill.name for l in intern.skills if l.skill and not l.is_mandatory)
            all_req = mandatory_skills.union(preferred_skills)

            matched = list(all_req.intersection(verified_skills))
            missing = list(all_req.difference(verified_skills))

            writer.writerow([
                idx,
                intern.title,
                intern.company,
                intern.domain or 'Software Development',
                intern.location or 'Remote',
                intern.internship_type or 'Remote',
                intern.stipend or 'Unpaid',
                round(float(r.match_score) * 100, 1) if float(r.match_score) <= 1.0 else round(float(r.match_score), 1),
                "; ".join(matched),
                "; ".join(missing),
                r.explanation or '',
                r.created_at.strftime('%Y-%m-%d %H:%M:%S') if r.created_at else ''
            ])

        return output.getvalue()

    def export_student_skill_gap_csv(self, user_id: int) -> str:
        """Exports all skill gap analyses performed by the student."""
        analyses = SkillGapAnalysis.query.filter_by(user_id=user_id).order_by(SkillGapAnalysis.analyzed_at.desc()).all()

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        writer.writerow([
            'Analysis ID',
            'Target Internship Title',
            'Company',
            'Domain',
            'Skill Readiness Coverage (%)',
            'Total Required Skills Count',
            'Matched Skills',
            'Missing Skills',
            'Analysis Date'
        ])

        for ga in analyses:
            intern = ga.internship
            matched = ga.get_matched_skills()
            missing = ga.get_missing_skills()
            total_req = len(matched) + len(missing)

            writer.writerow([
                ga.id,
                intern.title if intern else 'General Target',
                intern.company if intern else 'Industry Standard',
                intern.domain if intern else 'Technical',
                ga.coverage_percentage or 0.0,
                total_req,
                "; ".join(matched),
                "; ".join(missing),
                ga.analyzed_at.strftime('%Y-%m-%d %H:%M:%S') if ga.analyzed_at else ''
            ])

        return output.getvalue()

    def export_student_roadmap_csv(self, user_id: int) -> str:
        """Exports detailed breakdown of student learning roadmaps and module tasks."""
        roadmaps = LearningRoadmap.query.filter_by(user_id=user_id).order_by(LearningRoadmap.created_at.desc()).all()

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        writer.writerow([
            'Roadmap ID',
            'Roadmap Title',
            'Target Opportunity',
            'Overall Progress (%)',
            'Module Sequence',
            'Module Title',
            'Skill Name',
            'Duration (Weeks)',
            'Status',
            'Practical Capstone Task'
        ])

        for rm in roadmaps:
            intern_title = rm.internship.title if rm.internship else (rm.target_role or 'Career Path')
            for mod in sorted(rm.modules, key=lambda x: x.order_index or 0):
                writer.writerow([
                    rm.id,
                    rm.title,
                    intern_title,
                    rm.completion_percentage or 0.0,
                    mod.order_index or 1,
                    mod.title,
                    mod.skill_name,
                    mod.estimated_duration_weeks or 1,
                    mod.status or ('Completed' if mod.is_completed else 'Pending'),
                    mod.practical_task or ''
                ])

        return output.getvalue()

    # =========================================================================
    # 2. Administrator CSV Exports (Strictly Sanitize Sensitive Columns)
    # =========================================================================

    def export_admin_students_csv(self) -> str:
        """Exports sanitized student directory. NEVER exports passwords or hashes."""
        students = User.query.filter_by(role='student').order_by(User.created_at.desc()).all()

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        writer.writerow([
            'Student ID',
            'Full Name',
            'Email Address',
            'Mobile Phone',
            'Institution / College',
            'Degree',
            'Department / Major',
            'Current Semester',
            'Target Career Role',
            'AI Skill Cluster',
            'Verified Skills Count',
            'Has Resume Parsed',
            'Roadmap Progress (%)',
            'Account Active Status',
            'Account Created Date'
        ])

        for s in students:
            prof = s.profile
            skills_count = len(s.skills)
            has_resume = 'Yes' if len(s.resumes) > 0 else 'No'
            latest_rm = s.roadmaps[0] if s.roadmaps else None
            rm_progress = latest_rm.completion_percentage if latest_rm else 0.0
            is_active_str = 'Active' if s.is_active else 'Deactivated'

            writer.writerow([
                s.id,
                s.full_name,
                s.email,
                s.mobile or '',
                s.college or '',
                s.degree or '',
                s.department or '',
                s.semester or '',
                prof.target_role if prof else '',
                prof.cluster_name if prof else '',
                skills_count,
                has_resume,
                rm_progress,
                is_active_str,
                s.created_at.strftime('%Y-%m-%d %H:%M:%S') if s.created_at else ''
            ])

        return output.getvalue()

    def export_admin_internships_csv(self) -> str:
        """Exports all internship postings with requirements and status."""
        internships = Internship.query.order_by(Internship.created_at.desc()).all()

        output = io.StringIO()
        writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)

        writer.writerow([
            'Internship ID',
            'Role Title',
            'Company Name',
            'Domain / Field',
            'Work Mode',
            'Location',
            'Stipend',
            'Duration',
            'Application Deadline',
            'Application URL',
            'Mandatory Required Skills',
            'Preferred Skills',
            'Active Visibility Status',
            'Created Date'
        ])

        for i in internships:
            req_skills = [l.skill.name for l in i.skills if l.skill and l.is_mandatory]
            pref_skills = [l.skill.name for l in i.skills if l.skill and not l.is_mandatory]
            status_str = 'Active' if i.is_active else 'Inactive'
            deadline_str = i.application_deadline.strftime('%Y-%m-%d') if i.application_deadline else 'Open'

            writer.writerow([
                i.id,
                i.title,
                i.company,
                i.domain or 'Software Development',
                i.internship_type or 'Remote',
                i.location or 'Remote',
                i.stipend or 'Unpaid',
                i.duration or 'Flexible',
                deadline_str,
                i.application_url or '',
                "; ".join(req_skills),
                "; ".join(pref_skills),
                status_str,
                i.created_at.strftime('%Y-%m-%d %H:%M:%S') if i.created_at else ''
            ])

        return output.getvalue()
