"""
InternAI - Application Tracking Service Layer
Manages student internship application lifecycles, shortlist saving,
stage progression, interview schedules, feedback notes, and timeline analytics.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from collections import Counter
from sqlalchemy import or_, and_

from models import (
    db, User, Internship, InternshipApplication,
    VALID_STATUSES, STATUS_PROGRESS_INDEX
)

def utc_now():
    return datetime.now(timezone.utc)


class ApplicationService:

    # =========================================================================
    # 1. Query & List Applications
    # =========================================================================
    def get_student_applications(
        self,
        user_id: int,
        status_filter: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        per_page: int = 10
    ) -> Dict[str, Any]:
        """Queries tracked applications for the logged-in student with filters and search."""
        query = InternshipApplication.query.filter_by(user_id=user_id)

        if status_filter and status_filter.strip() and status_filter.lower() != 'all':
            query = query.filter(InternshipApplication.status.ilike(status_filter.strip()))

        if search and search.strip():
            term = f"%{search.strip()}%"
            query = query.join(Internship).filter(or_(
                Internship.title.ilike(term),
                Internship.company.ilike(term),
                Internship.domain.ilike(term),
                InternshipApplication.notes.ilike(term)
            ))

        query = query.order_by(InternshipApplication.updated_at.desc())

        total = query.count()
        apps = query.offset((page - 1) * per_page).limit(per_page).all()

        return {
            'total': total,
            'page': page,
            'per_page': per_page,
            'pages': (total + per_page - 1) // per_page if per_page else 1,
            'applications': [a.to_dict() for a in apps]
        }

    def get_application_by_id(self, user_id: int, application_id: int) -> Dict[str, Any]:
        """Retrieves a single application, enforcing student ownership."""
        app_obj = db.session.get(InternshipApplication, application_id)
        if not app_obj or app_obj.user_id != user_id:
            raise ValueError(f"Application #{application_id} not found or access denied.")
        return app_obj.to_dict()

    # =========================================================================
    # 2. Create, Shortlist, or Update Application
    # =========================================================================
    def create_or_save_application(self, user_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """Shortlists or creates an internship application record with duplicate prevention."""
        internship_id = data.get('internship_id')
        if not internship_id:
            raise ValueError("Internship ID is required.")

        internship = db.session.get(Internship, internship_id)
        if not internship:
            raise ValueError(f"Internship #{internship_id} not found.")

        # Check for existing application to avoid duplicate
        existing = InternshipApplication.query.filter_by(
            user_id=user_id,
            internship_id=internship_id
        ).first()

        status = data.get('status', 'Saved').strip()
        if status not in VALID_STATUSES:
            status = 'Saved'

        app_date = None
        app_date_str = data.get('application_date')
        if app_date_str:
            try:
                app_date = datetime.fromisoformat(app_date_str.replace('Z', '+00:00'))
            except Exception:
                app_date = utc_now()
        elif status != 'Saved':
            app_date = utc_now()

        interview_date = None
        interview_date_str = data.get('interview_date')
        if interview_date_str:
            try:
                interview_date = datetime.fromisoformat(interview_date_str.replace('Z', '+00:00'))
            except Exception:
                interview_date = None

        notes = data.get('notes', '').strip()
        interview_feedback = data.get('interview_feedback', '').strip()

        if existing:
            old_status = existing.status
            # Update existing if status transition or new notes
            if status != 'Saved' or existing.status == 'Saved':
                existing.status = status
            if notes:
                existing.notes = (existing.notes + "\n" + notes).strip() if existing.notes else notes
            if app_date and not existing.application_date:
                existing.application_date = app_date
            if interview_date:
                existing.interview_date = interview_date
            if interview_feedback:
                existing.interview_feedback = interview_feedback
            existing.updated_at = utc_now()
            db.session.commit()

            if old_status != existing.status:
                try:
                    from .notification_service import NotificationService
                    NotificationService().notify_application_status_changed(user_id, existing, old_status)
                except Exception:
                    pass

            return existing.to_dict()

        new_app = InternshipApplication(
            user_id=user_id,
            internship_id=internship_id,
            status=status,
            application_date=app_date,
            interview_date=interview_date,
            notes=notes,
            interview_feedback=interview_feedback
        )
        db.session.add(new_app)
        db.session.commit()

        # Phase 13 Notification Hook
        try:
            from .notification_service import NotificationService
            NotificationService().notify_application_created(user_id, new_app)
        except Exception:
            pass

        return new_app.to_dict()

    def update_application(self, user_id: int, application_id: int, data: Dict[str, Any]) -> Dict[str, Any]:
        """Updates status, interview details, feedback notes, and timeline stage."""
        app_obj = db.session.get(InternshipApplication, application_id)
        if not app_obj or app_obj.user_id != user_id:
            raise ValueError(f"Application #{application_id} not found or access denied.")

        old_status = app_obj.status

        if 'status' in data:
            new_status = data['status'].strip()
            if new_status not in VALID_STATUSES:
                raise ValueError(f"Invalid status '{new_status}'. Allowed: {', '.join(VALID_STATUSES)}")
            
            # Auto set application_date when moving from Saved to Applied/Assessment/Interview
            if app_obj.status == 'Saved' and new_status != 'Saved' and not app_obj.application_date:
                app_obj.application_date = utc_now()
            app_obj.status = new_status

        if 'application_date' in data:
            ad_str = data['application_date']
            if ad_str:
                try:
                    app_obj.application_date = datetime.fromisoformat(ad_str.replace('Z', '+00:00'))
                except Exception:
                    pass
            else:
                app_obj.application_date = None

        if 'interview_date' in data:
            id_str = data['interview_date']
            if id_str:
                try:
                    app_obj.interview_date = datetime.fromisoformat(id_str.replace('Z', '+00:00'))
                except Exception:
                    pass
            else:
                app_obj.interview_date = None

        if 'notes' in data:
            app_obj.notes = data['notes'].strip()

        if 'interview_feedback' in data:
            app_obj.interview_feedback = data['interview_feedback'].strip()

        app_obj.updated_at = utc_now()
        db.session.commit()

        # Phase 13 Notification Hook
        if old_status != app_obj.status:
            try:
                from .notification_service import NotificationService
                NotificationService().notify_application_status_changed(user_id, app_obj, old_status)
            except Exception:
                pass

        return app_obj.to_dict()

    def delete_application(self, user_id: int, application_id: int) -> bool:
        """Deletes an application record, enforcing student ownership."""
        app_obj = db.session.get(InternshipApplication, application_id)
        if not app_obj or app_obj.user_id != user_id:
            raise ValueError(f"Application #{application_id} not found or access denied.")

        db.session.delete(app_obj)
        db.session.commit()
        return True

    # =========================================================================
    # 3. Statistics & Chart Aggregations
    # =========================================================================
    def get_application_stats(self, user_id: int) -> Dict[str, Any]:
        """Calculates quantitative application funnel metrics and Chart.js datasets."""
        apps = InternshipApplication.query.filter_by(user_id=user_id).all()

        status_counts = Counter(a.status for a in apps)

        total_tracked = len(apps)
        total_saved = status_counts.get('Saved', 0)
        total_applied = sum(
            status_counts.get(s, 0)
            for s in ['Applied', 'Assessment', 'Interview Scheduled', 'Interview Completed', 'Selected', 'Rejected']
        )
        interviews_scheduled = status_counts.get('Interview Scheduled', 0)
        interviews_completed = status_counts.get('Interview Completed', 0)
        total_interviews = interviews_scheduled + interviews_completed
        total_selected = status_counts.get('Selected', 0)
        total_rejected = status_counts.get('Rejected', 0)
        total_withdrawn = status_counts.get('Withdrawn', 0)

        # Chart 1: Status Distribution
        status_labels = [s for s in VALID_STATUSES if status_counts.get(s, 0) > 0]
        status_data = [status_counts[s] for s in status_labels]
        if not status_labels:
            status_labels = ['Saved', 'Applied', 'Interview', 'Selected']
            status_data = [0, 0, 0, 0]

        # Chart 2: Monthly Activity Trends (Last 6 Months)
        now = utc_now()
        month_labels = []
        month_counts = Counter()

        for i in range(5, -1, -1):
            m_date = now - timedelta(days=i * 30)
            m_key = m_date.strftime('%b %Y')
            month_labels.append(m_key)

        for a in apps:
            ref_date = a.application_date or a.created_at
            if ref_date:
                m_key = ref_date.strftime('%b %Y')
                month_counts[m_key] += 1

        monthly_data = [month_counts.get(m, 0) for m in month_labels]

        return {
            'total_tracked': total_tracked,
            'total_saved': total_saved,
            'total_applied': total_applied,
            'interviews_scheduled': interviews_scheduled,
            'interviews_completed': interviews_completed,
            'total_interviews': total_interviews,
            'total_selected': total_selected,
            'total_rejected': total_rejected,
            'total_withdrawn': total_withdrawn,
            'status_distribution_chart': {
                'labels': status_labels,
                'data': status_data
            },
            'monthly_activity_chart': {
                'labels': month_labels,
                'data': monthly_data
            }
        }

    # =========================================================================
    # 4. Interview Calendar & Important Dates
    # =========================================================================
    def get_application_calendar(self, user_id: int) -> Dict[str, Any]:
        """Gathers scheduled interviews, completed interviews, and target deadlines."""
        apps = InternshipApplication.query.filter_by(user_id=user_id).all()
        now = utc_now()

        upcoming_interviews = []
        past_interviews = []
        deadlines = []

        for a in apps:
            intern = a.internship
            intern_title = intern.title if intern else "Internship"
            company = intern.company if intern else "Company"

            # Check interview date
            if a.interview_date:
                # Compare naive or aware
                dt = a.interview_date
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)

                event = {
                    'application_id': a.id,
                    'internship_id': a.internship_id,
                    'title': f"Interview: {intern_title}",
                    'company': company,
                    'status': a.status,
                    'interview_date': a.interview_date.isoformat(),
                    'notes': a.notes or '',
                    'is_upcoming': dt >= now
                }
                if dt >= now:
                    upcoming_interviews.append(event)
                else:
                    past_interviews.append(event)

            # Check deadline from internship
            if intern and intern.application_deadline:
                dl = intern.application_deadline
                if dl.tzinfo is None:
                    dl = dl.replace(tzinfo=timezone.utc)

                deadlines.append({
                    'application_id': a.id,
                    'internship_id': a.internship_id,
                    'title': f"Deadline: {intern_title}",
                    'company': company,
                    'deadline': intern.application_deadline.isoformat(),
                    'is_expired': dl < now
                })

        upcoming_interviews.sort(key=lambda x: x['interview_date'])
        past_interviews.sort(key=lambda x: x['interview_date'], reverse=True)
        deadlines.sort(key=lambda x: x['deadline'])

        return {
            'upcoming_interviews': upcoming_interviews,
            'past_interviews': past_interviews,
            'application_deadlines': deadlines
        }
