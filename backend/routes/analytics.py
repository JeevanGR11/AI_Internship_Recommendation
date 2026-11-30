"""
InternAI - Analytics Blueprint & Endpoints
Provides authenticated analytics aggregations for students and administrators.
"""

from flask import Blueprint, request, jsonify, session
from services.analytics_service import AnalyticsService
from routes.auth import login_required, admin_required

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')
analytics_service = AnalyticsService()

# =============================================================================
# 1. Student Analytics Endpoints
# =============================================================================

@analytics_bp.route('/student/overview', methods=['GET'])
@login_required
def get_student_overview():
    """Returns high-level holistic intelligence metrics for the active student."""
    try:
        user_id = session.get('user_id')
        data = analytics_service.get_student_overview(user_id)
        return jsonify({
            'success': True,
            'overview': data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/student/skills', methods=['GET'])
@login_required
def get_student_skills_analytics():
    """Returns student skill proficiency distributions, matched vs missing, and category breakdowns."""
    try:
        user_id = session.get('user_id')
        data = analytics_service.get_student_skills_analytics(user_id)
        return jsonify({
            'success': True,
            **data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/student/recommendations', methods=['GET'])
@login_required
def get_student_recommendations_analytics():
    """Returns deep recommendation breakdown, top matches, and explanation metrics."""
    try:
        user_id = session.get('user_id')
        data = analytics_service.get_student_recommendations_analytics(user_id)
        return jsonify({
            'success': True,
            **data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/student/roadmap', methods=['GET'])
@login_required
def get_student_roadmap_analytics():
    """Returns student learning roadmap momentum, module status, and time trajectories."""
    try:
        user_id = session.get('user_id')
        data = analytics_service.get_student_roadmap_analytics(user_id)
        return jsonify({
            'success': True,
            **data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# =============================================================================
# 2. Admin Analytics Endpoints
# =============================================================================

@analytics_bp.route('/admin/overview', methods=['GET'])
@admin_required
def get_admin_overview():
    """Returns platform-wide administrative analytics with dynamic temporal filtering (7, 30, 90, all)."""
    try:
        days_filter = request.args.get('days')
        data = analytics_service.get_admin_overview(days_filter)
        return jsonify({
            'success': True,
            **data
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/admin/trends', methods=['GET'])
@admin_required
def get_admin_trends():
    """Returns dynamic chronological datasets for admin Chart.js charts."""
    try:
        days_filter = request.args.get('days')
        data = analytics_service.get_admin_trends(days_filter)
        return jsonify({
            'success': True,
            'trends': data
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
