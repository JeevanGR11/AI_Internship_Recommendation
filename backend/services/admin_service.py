"""
InternAI - Admin Service Layer
Provides business logic for administrator dashboards, internship management CRUD,
student management, skills catalog maintenance, and platform activity monitoring.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy import or_, func
from collections import Counter
import json

from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap, ResumeRecord
)

def utc_now():
    return datetime.now(timezone.utc)

class AdminService:

    # =========================================================================
    # 1. Dashboard Statistics & Chart Aggregations
    # =========================================================================
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Calculates aggregate system metrics directly from MySQL/database."""
        total_students = User.query.filter_by(role='student').count()
        total_admins = User.query.filter_by(role='admin').count()
        total_internships = Internship.query.count()
        active_internships = Internship.query.filter_by(is_active=True).count()
        expired_internships = Internship.query.filter_by(is_active=False).count()
        total_recommendations = Recommendation.query.count()
        total_skill_gaps = SkillGapAnalysis.query.count()
        total_roadmaps = LearningRoadmap.query.count()
        total_skills = Skill.query.count()
        
        # Phase 12 Application tracking metrics
        from models import InternshipApplication
        total_applications = InternshipApplication.query.count()

        # Recent registrations
        recent_registrations = [
            {
                'id': u.id,
                'full_name': u.full_name,
                'email': u.email,
                'role': u.role,
                'created_at': u.created_at.isoformat() if u.created_at else None
            }
            for u in User.query.filter_by(role='student').order_by(User.created_at.desc()).limit(5).all()
        ]

        return {
            'total_students': total_students,
            'total_admins': total_admins,
            'total_internships': total_internships,
            'active_internships': active_internships,
            'expired_internships': expired_internships,
            'total_recommendations': total_recommendations,
            'total_skill_gaps': total_skill_gaps,
            'total_roadmaps': total_roadmaps,
            'total_skills': total_skills,
            'total_applications': total_applications,
            'recent_registrations': recent_registrations
        }

    def get_dashboard_charts(self) -> Dict[str, Any]:
        """Gathers aggregate distribution metrics for Chart.js administrative visualizations."""
        # A. Internship Category / Domain distribution
        domains_count = Counter()
        for i in Internship.query.all():
            domains_count[i.domain or 'Software Development'] += 1

        domain_chart = {
            'labels': list(domains_count.keys()),
            'data': list(domains_count.values())
        }

        # B. Work Mode / Internship Type distribution
        types_count = Counter()
        for i in Internship.query.all():
            w_mode = i.internship_type or 'Remote'
            types_count[w_mode] += 1

        work_mode_chart = {
            'labels': list(types_count.keys()),
            'data': list(types_count.values())
        }

        # C. Most frequently demanded technical skills
        skills_count = Counter()
        for link in InternshipSkill.query.all():
            if link.skill and link.internship and link.internship.is_active:
                skills_count[link.skill.name] += 1

        top_skills = skills_count.most_common(8)
        top_skills_chart = {
            'labels': [s[0] for s in top_skills] if top_skills else ['Python', 'SQL', 'React.js', 'Machine Learning'],
            'data': [s[1] for s in top_skills] if top_skills else [12, 10, 8, 7]
        }

        # D. Registration trend
        students = User.query.filter_by(role='student').order_by(User.created_at.asc()).all()
        date_groups = Counter()
        for s in students:
            if s.created_at:
                date_key = s.created_at.strftime('%b %d')
                date_groups[date_key] += 1

        registration_chart = {
            'labels': list(date_groups.keys()) if date_groups else ['Initial', 'Current'],
            'data': list(date_groups.values()) if date_groups else [1, len(students)]
        }

        return {
            'domain_chart': domain_chart,
            'work_mode_chart': work_mode_chart,
            'top_skills_chart': top_skills_chart,
            'registration_chart': registration_chart
        }

    # =========================================================================
    # 2. Internship Management CRUD
    # =========================================================================
    def get_internships(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str = '',
        domain: str = '',
        location: str = '',
        work_mode: str = '',
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Queries internships with search, category filters, and pagination."""
        query = Internship.query

        if search:
            query = query.filter(or_(
                Internship.title.ilike(f'%{search}%'),
                Internship.company.ilike(f'%{search}%'),
                Internship.description.ilike(f'%{search}%')
            ))

        if domain:
            query = query.filter(Internship.domain.ilike(f'%{domain}%'))

        if location:
            query = query.filter(Internship.location.ilike(f'%{location}%'))

        if work_mode:
            query = query.filter(Internship.internship_type.ilike(f'%{work_mode}%'))

        if is_active is not None:
            query = query.filter(Internship.is_active == is_active)

        query = query.order_by(Internship.created_at.desc())

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()

        return {
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if per_page else 1,
            'internships': [item.to_dict() for item in items]
        }

    def get_internship_by_id(self, internship_id: int) -> Dict[str, Any]:
        internship = db.session.get(Internship, internship_id)
        if not internship:
            raise ValueError(f"Internship with ID {internship_id} not found.")
        return internship.to_dict()

    def create_internship(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Creates a new internship listing with required and preferred skill linkages."""
        title = data.get('title', '').strip()
        company = data.get('company', '').strip()
        location = data.get('location', 'Remote').strip()
        domain = data.get('domain') or data.get('category') or 'Software Development'
        internship_type = data.get('internship_type') or data.get('work_mode') or 'Remote'
        stipend = data.get('stipend', '').strip()
        duration = data.get('duration', '').strip()
        description = data.get('description', '').strip()
        application_url = data.get('application_url', '').strip()
        eligibility = data.get('eligibility_criteria', '').strip()
        education = data.get('education_requirements', '').strip()
        is_active = bool(data.get('is_active', True))

        deadline_str = data.get('application_deadline')
        deadline_dt = None
        if deadline_str:
            try:
                deadline_dt = datetime.fromisoformat(deadline_str.replace('Z', '+00:00'))
            except Exception:
                deadline_dt = None

        if not title:
            raise ValueError("Internship title is required.")
        if not company:
            raise ValueError("Company name is required.")
        if not description:
            raise ValueError("Internship description is required.")

        internship = Internship(
            title=title,
            company=company,
            location=location,
            domain=domain,
            internship_type=internship_type,
            stipend=stipend,
            duration=duration,
            application_deadline=deadline_dt,
            application_url=application_url,
            eligibility_criteria=eligibility,
            education_requirements=education,
            description=description,
            is_active=is_active
        )
        db.session.add(internship)
        db.session.flush()

        # Link mandatory required skills
        req_skills_raw = data.get('required_skills') or []
        if isinstance(req_skills_raw, str):
            req_skills_raw = [s.strip() for s in req_skills_raw.split(',') if s.strip()]

        for s_name in req_skills_raw:
            skill_obj = Skill.query.filter(Skill.name.ilike(s_name.strip())).first()
            if not skill_obj:
                skill_obj = Skill(name=s_name.strip(), category=domain)
                db.session.add(skill_obj)
                db.session.flush()

            link = InternshipSkill(
                internship_id=internship.id,
                skill_id=skill_obj.id,
                is_mandatory=True
            )
            db.session.add(link)

        # Link preferred skills
        pref_skills_raw = data.get('preferred_skills') or []
        if isinstance(pref_skills_raw, str):
            pref_skills_raw = [s.strip() for s in pref_skills_raw.split(',') if s.strip()]

        for p_name in pref_skills_raw:
            skill_obj = Skill.query.filter(Skill.name.ilike(p_name.strip())).first()
            if not skill_obj:
                skill_obj = Skill(name=p_name.strip(), category=domain)
                db.session.add(skill_obj)
                db.session.flush()

            link = InternshipSkill(
                internship_id=internship.id,
                skill_id=skill_obj.id,
                is_mandatory=False
            )
            db.session.add(link)

        db.session.commit()
        return internship.to_dict()

    def update_internship(self, internship_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """Updates internship fields and refreshes skill links."""
        internship = db.session.get(Internship, internship_id)
        if not internship:
            raise ValueError(f"Internship with ID {internship_id} not found.")

        if 'title' in data: internship.title = data['title'].strip()
        if 'company' in data: internship.company = data['company'].strip()
        if 'location' in data: internship.location = data['location'].strip()
        if 'domain' in data: internship.domain = data['domain'].strip()
        if 'category' in data: internship.domain = data['category'].strip()
        if 'internship_type' in data: internship.internship_type = data['internship_type'].strip()
        if 'work_mode' in data: internship.internship_type = data['work_mode'].strip()
        if 'stipend' in data: internship.stipend = data['stipend'].strip()
        if 'duration' in data: internship.duration = data['duration'].strip()
        if 'description' in data: internship.description = data['description'].strip()
        if 'application_url' in data: internship.application_url = data['application_url'].strip()
        if 'eligibility_criteria' in data: internship.eligibility_criteria = data['eligibility_criteria'].strip()
        if 'education_requirements' in data: internship.education_requirements = data['education_requirements'].strip()
        if 'is_active' in data: internship.is_active = bool(data['is_active'])

        if 'application_deadline' in data:
            d_str = data['application_deadline']
            if d_str:
                try:
                    internship.application_deadline = datetime.fromisoformat(d_str.replace('Z', '+00:00'))
                except Exception:
                    pass
            else:
                internship.application_deadline = None

        # Re-link skills if specified in update
        if 'required_skills' in data or 'preferred_skills' in data:
            # Clear old skill associations
            InternshipSkill.query.filter_by(internship_id=internship.id).delete()
            db.session.flush()

            req_skills = data.get('required_skills') or []
            if isinstance(req_skills, str):
                req_skills = [s.strip() for s in req_skills.split(',') if s.strip()]

            for s_name in req_skills:
                skill_obj = Skill.query.filter(Skill.name.ilike(s_name.strip())).first()
                if not skill_obj:
                    skill_obj = Skill(name=s_name.strip(), category=internship.domain)
                    db.session.add(skill_obj)
                    db.session.flush()

                db.session.add(InternshipSkill(
                    internship_id=internship.id,
                    skill_id=skill_obj.id,
                    is_mandatory=True
                ))

            pref_skills = data.get('preferred_skills') or []
            if isinstance(pref_skills, str):
                pref_skills = [s.strip() for s in pref_skills.split(',') if s.strip()]

            for p_name in pref_skills:
                skill_obj = Skill.query.filter(Skill.name.ilike(p_name.strip())).first()
                if not skill_obj:
                    skill_obj = Skill(name=p_name.strip(), category=internship.domain)
                    db.session.add(skill_obj)
                    db.session.flush()

                db.session.add(InternshipSkill(
                    internship_id=internship.id,
                    skill_id=skill_obj.id,
                    is_mandatory=False
                ))

        internship.updated_at = utc_now()
        db.session.commit()
        return internship.to_dict()

    def delete_internship(self, internship_id: int) -> bool:
        """Deletes an internship record safely with cascading."""
        internship = db.session.get(Internship, internship_id)
        if not internship:
            raise ValueError(f"Internship with ID {internship_id} not found.")

        db.session.delete(internship)
        db.session.commit()
        return True

    # =========================================================================
    # 3. Student Management
    # =========================================================================
    def get_students(
        self,
        page: int = 1,
        per_page: int = 10,
        search: str = '',
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Queries registered student accounts with verification stats and search."""
        query = User.query.filter_by(role='student')

        if search:
            query = query.filter(or_(
                User.full_name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.college.ilike(f'%{search}%'),
                User.department.ilike(f'%{search}%')
            ))

        if is_active is not None:
            query = query.filter(User.is_active == is_active)

        query = query.order_by(User.created_at.desc())

        total = query.count()
        students = query.offset((page - 1) * per_page).limit(per_page).all()

        results = []
        for s in students:
            # Verified skills count
            skills_count = len(s.skills)
            # Latest resume record
            has_resume = len(s.resumes) > 0
            # Recommendations count
            recs_count = len(s.recommendations)
            # Roadmap completion %
            latest_roadmap = s.roadmaps[0] if s.roadmaps else None
            roadmap_progress = float(latest_roadmap.completion_percentage) if latest_roadmap else 0.0

            results.append({
                'id': s.id,
                'full_name': s.full_name,
                'email': s.email,
                'mobile': s.mobile,
                'college': s.college,
                'degree': s.degree,
                'department': s.department,
                'semester': s.semester,
                'is_active': s.is_active if s.is_active is not None else True,
                'verified_skills_count': skills_count,
                'has_resume': has_resume,
                'recommendations_count': recs_count,
                'roadmap_progress': roadmap_progress,
                'created_at': s.created_at.isoformat() if s.created_at else None
            })

        return {
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if per_page else 1,
            'students': results
        }

    def get_student_detail(self, student_id: int) -> Dict[str, Any]:
        """Returns student academic profile, verified skills, and learning metrics."""
        student = db.session.get(User, student_id)
        if not student:
            raise ValueError(f"Student with ID {student_id} not found.")

        profile_data = student.profile.to_dict() if student.profile else {}
        skills_data = [ss.to_dict() for ss in student.skills]
        resumes_data = [r.to_dict() for r in student.resumes]
        roadmaps_data = [rm.to_dict() for rm in student.roadmaps]

        return {
            'student': student.to_dict(),
            'profile': profile_data,
            'verified_skills': skills_data,
            'resumes': resumes_data,
            'recommendations_count': len(student.recommendations),
            'roadmaps': roadmaps_data
        }

    def update_student_status(self, student_id: int, is_active: bool) -> Dict[str, Any]:
        """Activates or deactivates student account access."""
        student = db.session.get(User, student_id)
        if not student:
            raise ValueError(f"Student with ID {student_id} not found.")

        student.is_active = is_active
        db.session.commit()
        return {
            'student_id': student.id,
            'is_active': student.is_active
        }

    # =========================================================================
    # 4. Skill Management CRUD
    # =========================================================================
    def get_skills(
        self,
        page: int = 1,
        per_page: int = 20,
        search: str = '',
        category: str = ''
    ) -> Dict[str, Any]:
        """Returns skills with student possession and internship demand counts."""
        query = Skill.query

        if search:
            query = query.filter(Skill.name.ilike(f'%{search}%'))

        if category:
            query = query.filter(Skill.category.ilike(f'%{category}%'))

        query = query.order_by(Skill.name.asc())

        total = query.count()
        skills = query.offset((page - 1) * per_page).limit(per_page).all()

        results = []
        for sk in skills:
            s_dict = sk.to_dict()
            s_dict['student_count'] = len(sk.student_associations)
            s_dict['internship_count'] = len(sk.internship_associations)
            results.append(s_dict)

        return {
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if per_page else 1,
            'skills': results
        }

    def create_skill(self, name: str, category: str, aliases: List[str] = None) -> Dict[str, Any]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Skill name cannot be empty.")

        existing = Skill.query.filter(Skill.name.ilike(clean_name)).first()
        if existing:
            raise ValueError(f"Skill '{clean_name}' already exists in catalog.")

        skill = Skill(name=clean_name, category=category.strip() or 'Technical')
        if aliases:
            skill.set_aliases(aliases)

        db.session.add(skill)
        db.session.commit()
        return skill.to_dict()

    def update_skill(self, skill_id: int, name: str, category: str, aliases: List[str] = None) -> Dict[str, Any]:
        skill = db.session.get(Skill, skill_id)
        if not skill:
            raise ValueError(f"Skill with ID {skill_id} not found.")

        clean_name = name.strip()
        if clean_name and clean_name.lower() != skill.name.lower():
            dup = Skill.query.filter(Skill.name.ilike(clean_name)).first()
            if dup:
                raise ValueError(f"Another skill named '{clean_name}' already exists.")
            skill.name = clean_name

        if category:
            skill.category = category.strip()

        if aliases is not None:
            skill.set_aliases(aliases)

        db.session.commit()
        return skill.to_dict()

    def delete_skill(self, skill_id: int) -> bool:
        skill = db.session.get(Skill, skill_id)
        if not skill:
            raise ValueError(f"Skill with ID {skill_id} not found.")

        # Safe deletion: remove associations
        StudentSkill.query.filter_by(skill_id=skill.id).delete()
        InternshipSkill.query.filter_by(skill_id=skill.id).delete()

        db.session.delete(skill)
        db.session.commit()
        return True

    # =========================================================================
    # 5. Platform Activity Feed
    # =========================================================================
    def get_platform_activity(self, limit: int = 25) -> List[Dict[str, Any]]:
        """Collects unified chronological activity log across platform subsystems."""
        events = []

        # Recent registrations
        recent_users = User.query.filter_by(role='student').order_by(User.created_at.desc()).limit(10).all()
        for u in recent_users:
            events.append({
                'type': 'registration',
                'title': f"Student Registered: {u.full_name}",
                'details': f"{u.email} ({u.department or u.college})",
                'timestamp': u.created_at.isoformat() if u.created_at else None,
                'raw_time': u.created_at or utc_now(),
                'badge_class': 'bg-success-subtle text-success',
                'icon': 'bi-person-plus-fill'
            })

        # Recent internships added
        recent_interns = Internship.query.order_by(Internship.created_at.desc()).limit(10).all()
        for i in recent_interns:
            events.append({
                'type': 'internship',
                'title': f"Internship Posted: {i.title}",
                'details': f"{i.company} &bull; {i.domain} ({i.location})",
                'timestamp': i.created_at.isoformat() if i.created_at else None,
                'raw_time': i.created_at or utc_now(),
                'badge_class': 'bg-primary-subtle text-primary',
                'icon': 'bi-briefcase-fill'
            })

        # Recent learning roadmaps
        recent_roadmaps = LearningRoadmap.query.order_by(LearningRoadmap.created_at.desc()).limit(10).all()
        for rm in recent_roadmaps:
            user_name = rm.user.full_name if rm.user else 'Student'
            events.append({
                'type': 'roadmap',
                'title': f"Learning Roadmap Generated: {rm.title}",
                'details': f"Student: {user_name} ({rm.completion_percentage}% Progress)",
                'timestamp': rm.created_at.isoformat() if rm.created_at else None,
                'raw_time': rm.created_at or utc_now(),
                'badge_class': 'bg-purple-subtle text-purple',
                'icon': 'bi-signpost-split-fill'
            })

        # Recent skill gap evaluations
        recent_gaps = SkillGapAnalysis.query.order_by(SkillGapAnalysis.analyzed_at.desc()).limit(10).all()
        for g in recent_gaps:
            user_name = g.user.full_name if g.user else 'Student'
            intern_title = g.internship.title if g.internship else 'Opportunity'
            events.append({
                'type': 'skill_gap',
                'title': f"Skill Gap Analyzed for {user_name}",
                'details': f"Target: {intern_title} &bull; Coverage: {g.coverage_percentage}%",
                'timestamp': g.analyzed_at.isoformat() if g.analyzed_at else None,
                'raw_time': g.analyzed_at or utc_now(),
                'badge_class': 'bg-amber-subtle text-warning',
                'icon': 'bi-pie-chart-fill'
            })

        # Sort descending by timestamp
        events.sort(key=lambda x: x['raw_time'], reverse=True)

        # Remove raw_time before returning
        for e in events:
            del e['raw_time']

        return events[:limit]
