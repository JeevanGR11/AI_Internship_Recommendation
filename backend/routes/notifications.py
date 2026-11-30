"""
InternAI - Notifications Routes Blueprint
Endpoints for student notification retrieval, unread count badge,
mark-as-read toggling, preferences management, and scheduled check execution.
"""

from flask import Blueprint, request, jsonify, session
from services import NotificationService, EmailService
from .auth import login_required

notifications_bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')
service = NotificationService()
email_service = EmailService()


@notifications_bp.route('', methods=['GET'])
@login_required
def get_notifications():
    """
    GET /api/notifications
    Fetches the student's notifications with optional type filter, unread filter, and pagination.
    Query params: type, unread_only, page, per_page
    """
    user_id = session.get('user_id')
    filter_type = request.args.get('type', 'all').strip()
    unread_only = request.args.get('unread_only', 'false').lower() in ('true', '1')

    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 15))
    except (ValueError, TypeError):
        page = 1
        per_page = 15

    try:
        data = service.get_student_notifications(
            user_id=user_id,
            filter_type=filter_type,
            unread_only=unread_only,
            page=page,
            per_page=per_page
        )
        return jsonify({
            'success': True,
            **data
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve notifications: {str(e)}"}), 500


@notifications_bp.route('/unread-count', methods=['GET'])
@login_required
def get_unread_count():
    """
    GET /api/notifications/unread-count
    Returns the real-time number of unread notifications for navbar bell badge.
    """
    user_id = session.get('user_id')
    try:
        count = service.get_unread_count(user_id=user_id)
        return jsonify({
            'success': True,
            'unread_count': count
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/<int:notification_id>/read', methods=['PATCH'])
@login_required
def mark_notification_read(notification_id):
    """
    PATCH /api/notifications/<id>/read
    Marks a specific notification as read.
    """
    user_id = session.get('user_id')
    try:
        notif = service.mark_as_read(user_id=user_id, notification_id=notification_id)
        unread_count = service.get_unread_count(user_id=user_id)
        return jsonify({
            'success': True,
            'message': 'Notification marked as read.',
            'notification': notif,
            'unread_count': unread_count
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/read-all', methods=['PATCH'])
@login_required
def mark_all_read():
    """
    PATCH /api/notifications/read-all
    Marks all notifications for the current student as read.
    """
    user_id = session.get('user_id')
    try:
        count = service.mark_all_as_read(user_id=user_id)
        return jsonify({
            'success': True,
            'message': f"Marked {count} notification(s) as read.",
            'updated_count': count,
            'unread_count': 0
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/<int:notification_id>', methods=['DELETE'])
@login_required
def delete_notification(notification_id):
    """
    DELETE /api/notifications/<id>
    Removes a notification from the student's notification center.
    """
    user_id = session.get('user_id')
    try:
        service.delete_notification(user_id=user_id, notification_id=notification_id)
        unread_count = service.get_unread_count(user_id=user_id)
        return jsonify({
            'success': True,
            'message': f"Notification #{notification_id} deleted.",
            'unread_count': unread_count
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/preferences', methods=['GET'])
@login_required
def get_preferences():
    """
    GET /api/notifications/preferences
    Retrieves student's notification settings (in-app and email channels).
    """
    user_id = session.get('user_id')
    try:
        pref = service.get_or_create_preferences(user_id=user_id)
        mail_status = email_service.get_configuration_status()
        return jsonify({
            'success': True,
            'preferences': pref.to_dict(),
            'mail_status': mail_status
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/preferences', methods=['PUT'])
@login_required
def update_preferences():
    """
    PUT /api/notifications/preferences
    Updates student's alert preferences.
    """
    user_id = session.get('user_id')
    data = request.get_json() or {}
    try:
        updated = service.update_preferences(user_id=user_id, data=data)
        return jsonify({
            'success': True,
            'message': 'Notification preferences updated.',
            'preferences': updated
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/run-checks', methods=['POST'])
@login_required
def run_checks_endpoint():
    """
    POST /api/notifications/run-checks
    Manually triggers scheduled reminder checks (deadlines, interviews, learning roadmaps).
    """
    try:
        stats = service.run_all_scheduled_checks()
        return jsonify({
            'success': True,
            'message': 'Scheduled notification checks executed.',
            'stats': stats
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@notifications_bp.route('/mail-status', methods=['GET'])
@login_required
def get_mail_status():
    """
    GET /api/notifications/mail-status
    Returns status of SMTP mail server configuration.
    """
    try:
        status = email_service.get_configuration_status()
        return jsonify({
            'success': True,
            'mail_status': status
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
