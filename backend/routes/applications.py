"""
InternAI - Applications Routes Blueprint
Endpoints for student internship application tracking, shortlisting,
interview scheduling, status updates, timeline progress, and analytics.
"""

from flask import Blueprint, request, jsonify, session
from services import ApplicationService
from .auth import login_required

applications_bp = Blueprint('applications', __name__, url_prefix='/api/applications')
service = ApplicationService()


@applications_bp.route('', methods=['GET'])
@login_required
def list_applications():
    """
    GET /api/applications
    Fetches the student's tracked applications with optional status filter, search, and pagination.
    Query params: status, search, page, per_page
    """
    user_id = session.get('user_id')
    status_filter = request.args.get('status', 'all')
    search = request.args.get('search', '')
    
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
    except (ValueError, TypeError):
        page = 1
        per_page = 20

    try:
        data = service.get_student_applications(
            user_id=user_id,
            status_filter=status_filter,
            search=search,
            page=page,
            per_page=per_page
        )
        return jsonify({
            'success': True,
            **data
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve applications: {str(e)}"}), 500


@applications_bp.route('', methods=['POST'])
@login_required
def create_application():
    """
    POST /api/applications
    Creates a new application entry or shortlists an internship.
    JSON payload: internship_id, status, application_date, interview_date, notes, interview_feedback
    """
    user_id = session.get('user_id')
    payload = request.get_json() or {}

    if not payload.get('internship_id'):
        return jsonify({'success': False, 'error': 'internship_id is required'}), 400

    try:
        result = service.create_or_save_application(user_id=user_id, data=payload)
        return jsonify({
            'success': True,
            'message': f"Application {result['status']} successfully recorded.",
            'application': result
        }), 201
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to record application: {str(e)}"}), 500


@applications_bp.route('/<int:application_id>', methods=['GET'])
@login_required
def get_application(application_id):
    """
    GET /api/applications/<id>
    Retrieves full details for a single application.
    """
    user_id = session.get('user_id')

    try:
        app_data = service.get_application_by_id(user_id=user_id, application_id=application_id)
        return jsonify({
            'success': True,
            'application': app_data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to fetch application: {str(e)}"}), 500


@applications_bp.route('/<int:application_id>', methods=['PUT', 'PATCH'])
@login_required
def update_application(application_id):
    """
    PUT /api/applications/<id>
    Updates status, interview details, notes, or feedback for an application.
    """
    user_id = session.get('user_id')
    payload = request.get_json() or {}

    try:
        updated = service.update_application(user_id=user_id, application_id=application_id, data=payload)
        return jsonify({
            'success': True,
            'message': 'Application updated successfully.',
            'application': updated
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to update application: {str(e)}"}), 500


@applications_bp.route('/<int:application_id>', methods=['DELETE'])
@login_required
def delete_application(application_id):
    """
    DELETE /api/applications/<id>
    Removes an application from tracking.
    """
    user_id = session.get('user_id')

    try:
        service.delete_application(user_id=user_id, application_id=application_id)
        return jsonify({
            'success': True,
            'message': f"Application #{application_id} removed from tracker."
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to delete application: {str(e)}"}), 500


@applications_bp.route('/stats', methods=['GET'])
@login_required
def get_application_stats():
    """
    GET /api/applications/stats
    Returns application metrics and chart datasets for the student.
    """
    user_id = session.get('user_id')

    try:
        stats = service.get_application_stats(user_id=user_id)
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to compute statistics: {str(e)}"}), 500


@applications_bp.route('/calendar', methods=['GET'])
@login_required
def get_application_calendar():
    """
    GET /api/applications/calendar
    Returns upcoming/past interviews and application deadlines.
    """
    user_id = session.get('user_id')

    try:
        calendar = service.get_application_calendar(user_id=user_id)
        return jsonify({
            'success': True,
            'calendar': calendar
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to load interview calendar: {str(e)}"}), 500
