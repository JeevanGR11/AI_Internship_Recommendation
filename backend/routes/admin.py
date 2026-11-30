"""
InternAI - Admin Blueprint & Endpoints
Provides authenticated admin REST API endpoints for analytics dashboards,
internship CRUD, student management, technical skills maintenance, and activity feeds.
Protected by the @admin_required decorator (returns 403 for non-admins).
"""

from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, session
from services.admin_service import AdminService
from services.notification_service import NotificationService
from routes.auth import admin_required
from models import db, Announcement

def utc_now():
    return datetime.now(timezone.utc)

admin_bp = Blueprint('admin', __name__, url_prefix='/api/admin')
admin_service = AdminService()
notification_service = NotificationService()


# =============================================================================
# 1. Dashboard Analytics & Visualizations
# =============================================================================

@admin_bp.route('/dashboard/stats', methods=['GET'])
@admin_required
def get_dashboard_stats():
    """Returns aggregate system metrics computed directly from database."""
    try:
        stats = admin_service.get_dashboard_stats()
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/dashboard/charts', methods=['GET'])
@admin_required
def get_dashboard_charts():
    """Returns dataset metrics formatted for Chart.js administrative visualizations."""
    try:
        charts = admin_service.get_dashboard_charts()
        return jsonify({
            'success': True,
            'charts': charts
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# 2. Internship Management CRUD
# =============================================================================

@admin_bp.route('/internships', methods=['GET'])
@admin_required
def list_internships():
    """Lists internships with search, category/location/work_mode filters, and pagination."""
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = max(1, min(100, int(request.args.get('per_page', 10))))
        search = request.args.get('search', '').strip()
        domain = request.args.get('domain', '').strip()
        location = request.args.get('location', '').strip()
        work_mode = request.args.get('work_mode', '').strip()

        is_active_param = request.args.get('is_active')
        is_active = None
        if is_active_param is not None and is_active_param != '':
            is_active = is_active_param.lower() in ('true', '1', 'yes')

        data = admin_service.get_internships(
            page=page,
            per_page=per_page,
            search=search,
            domain=domain,
            location=location,
            work_mode=work_mode,
            is_active=is_active
        )
        return jsonify({
            'success': True,
            **data
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/internships', methods=['POST'])
@admin_required
def create_internship():
    """Creates a new internship listing with required and preferred skill associations."""
    try:
        data = request.get_json() or {}
        internship = admin_service.create_internship(data)
        return jsonify({
            'success': True,
            'message': 'Internship created successfully',
            'internship': internship
        }), 201
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/internships/<int:internship_id>', methods=['GET'])
@admin_required
def get_internship(internship_id):
    """Retrieves single internship detail."""
    try:
        internship = admin_service.get_internship_by_id(internship_id)
        return jsonify({
            'success': True,
            'internship': internship
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/internships/<int:internship_id>', methods=['PUT'])
@admin_required
def update_internship(internship_id):
    """Updates an existing internship and refreshes skill links."""
    try:
        data = request.get_json() or {}
        internship = admin_service.update_internship(internship_id, data)
        return jsonify({
            'success': True,
            'message': 'Internship updated successfully',
            'internship': internship
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/internships/<int:internship_id>', methods=['DELETE'])
@admin_required
def delete_internship(internship_id):
    """Deletes an internship safely."""
    try:
        admin_service.delete_internship(internship_id)
        return jsonify({
            'success': True,
            'message': 'Internship deleted successfully'
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# 3. Student Management
# =============================================================================

@admin_bp.route('/students', methods=['GET'])
@admin_required
def list_students():
    """Lists student accounts with verification stats and search."""
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = max(1, min(100, int(request.args.get('per_page', 10))))
        search = request.args.get('search', '').strip()

        is_active_param = request.args.get('is_active')
        is_active = None
        if is_active_param is not None and is_active_param != '':
            is_active = is_active_param.lower() in ('true', '1', 'yes')

        data = admin_service.get_students(
            page=page,
            per_page=per_page,
            search=search,
            is_active=is_active
        )
        return jsonify({
            'success': True,
            **data
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/students/<int:student_id>', methods=['GET'])
@admin_required
def get_student(student_id):
    """Retrieves comprehensive student profile, verified skills, and roadmap progress."""
    try:
        data = admin_service.get_student_detail(student_id)
        return jsonify({
            'success': True,
            **data
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/students/<int:student_id>/status', methods=['PATCH'])
@admin_required
def update_student_status(student_id):
    """Activates or deactivates student account access."""
    try:
        data = request.get_json() or {}
        if 'is_active' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing is_active field in request body.'
            }), 400

        is_active = bool(data['is_active'])
        res = admin_service.update_student_status(student_id, is_active)
        status_text = 'activated' if is_active else 'deactivated'
        return jsonify({
            'success': True,
            'message': f'Student account {status_text} successfully',
            **res
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# 4. Technical Skills Management CRUD
# =============================================================================

@admin_bp.route('/skills', methods=['GET'])
@admin_required
def list_skills():
    """Lists technical skills with student count and internship demand count."""
    try:
        page = max(1, int(request.args.get('page', 1)))
        per_page = max(1, min(100, int(request.args.get('per_page', 20))))
        search = request.args.get('search', '').strip()
        category = request.args.get('category', '').strip()

        data = admin_service.get_skills(
            page=page,
            per_page=per_page,
            search=search,
            category=category
        )
        return jsonify({
            'success': True,
            **data
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/skills', methods=['POST'])
@admin_required
def create_skill():
    """Adds a new skill to the platform catalog."""
    try:
        data = request.get_json() or {}
        name = data.get('name', '').strip()
        category = data.get('category', '').strip()
        aliases = data.get('aliases') or []
        if isinstance(aliases, str):
            aliases = [a.strip() for a in aliases.split(',') if a.strip()]

        skill = admin_service.create_skill(name, category, aliases)
        return jsonify({
            'success': True,
            'message': 'Skill created successfully',
            'skill': skill
        }), 201
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/skills/<int:skill_id>', methods=['PUT'])
@admin_required
def update_skill(skill_id):
    """Updates a skill name, category, or alias keywords."""
    try:
        data = request.get_json() or {}
        name = data.get('name', '').strip()
        category = data.get('category', '').strip()
        aliases = data.get('aliases')
        if isinstance(aliases, str):
            aliases = [a.strip() for a in aliases.split(',') if a.strip()]

        skill = admin_service.update_skill(skill_id, name, category, aliases)
        return jsonify({
            'success': True,
            'message': 'Skill updated successfully',
            'skill': skill
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 400
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@admin_bp.route('/skills/<int:skill_id>', methods=['DELETE'])
@admin_required
def delete_skill(skill_id):
    """Deletes a skill from the catalog and disassociates safely."""
    try:
        admin_service.delete_skill(skill_id)
        return jsonify({
            'success': True,
            'message': 'Skill deleted successfully'
        }), 200
    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# 5. Platform Activity Feed
# =============================================================================

@admin_bp.route('/activity', methods=['GET'])
@admin_required
def get_activity():
    """Retrieves real-time chronological platform activity events."""
    try:
        limit = max(1, min(100, int(request.args.get('limit', 25))))
        activities = admin_service.get_platform_activity(limit)
        return jsonify({
            'success': True,
            'activities': activities
        }), 200
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# =============================================================================
# 6. Admin Announcements Management (Phase 13)
# =============================================================================

@admin_bp.route('/announcements', methods=['GET'])
@admin_required
def list_announcements():
    """Retrieves all broadcast announcements."""
    try:
        announcements = Announcement.query.order_by(Announcement.created_at.desc()).all()
        return jsonify({
            'success': True,
            'announcements': [a.to_dict() for a in announcements]
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/announcements', methods=['POST'])
@admin_required
def create_announcement():
    """Creates a new broadcast announcement and optionally broadcasts it immediately."""
    data = request.get_json() or {}
    title = data.get('title', '').strip()
    content = data.get('content', '').strip()
    priority = data.get('priority', 'Normal').strip()
    broadcast_now = data.get('broadcast_now', True)

    if not title or not content:
        return jsonify({'success': False, 'error': 'Title and content are required.'}), 400

    try:
        admin_id = session.get('user_id')
        ann = Announcement(
            admin_id=admin_id,
            title=title,
            content=content,
            priority=priority,
            is_active=True
        )
        db.session.add(ann)
        db.session.commit()

        sent_count = 0
        if broadcast_now:
            sent_count = notification_service.broadcast_announcement(ann.id)

        return jsonify({
            'success': True,
            'message': f"Announcement created{' and dispatched to ' + str(sent_count) + ' student(s)' if broadcast_now else ''}.",
            'announcement': ann.to_dict(),
            'students_notified': sent_count
        }), 201
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/announcements/<int:announcement_id>', methods=['PUT'])
@admin_required
def update_announcement(announcement_id):
    """Updates an existing announcement's title, content, priority, or active status."""
    ann = db.session.get(Announcement, announcement_id)
    if not ann:
        return jsonify({'success': False, 'error': f"Announcement #{announcement_id} not found."}), 404

    data = request.get_json() or {}
    try:
        if 'title' in data and data['title'].strip():
            ann.title = data['title'].strip()
        if 'content' in data and data['content'].strip():
            ann.content = data['content'].strip()
        if 'priority' in data:
            ann.priority = data['priority'].strip()
        if 'is_active' in data:
            ann.is_active = bool(data['is_active'])

        ann.updated_at = utc_now()
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Announcement updated successfully.',
            'announcement': ann.to_dict()
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/announcements/<int:announcement_id>', methods=['DELETE'])
@admin_required
def delete_announcement(announcement_id):
    """Deletes an announcement from the system."""
    ann = db.session.get(Announcement, announcement_id)
    if not ann:
        return jsonify({'success': False, 'error': f"Announcement #{announcement_id} not found."}), 404

    try:
        db.session.delete(ann)
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f"Announcement #{announcement_id} deleted."
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@admin_bp.route('/announcements/<int:announcement_id>/broadcast', methods=['POST'])
@admin_required
def broadcast_announcement_endpoint(announcement_id):
    """Triggers immediate re-broadcast of an existing announcement to all students."""
    try:
        count = notification_service.broadcast_announcement(announcement_id)
        return jsonify({
            'success': True,
            'message': f"Announcement broadcast dispatched to {count} students.",
            'students_notified': count
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
