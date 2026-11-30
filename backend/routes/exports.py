"""
InternAI - CSV Data Exports Blueprint & Endpoints
Provides authenticated and role-authorized CSV data downloads with Excel UTF-8 BOM encoding.
"""

from flask import Blueprint, request, jsonify, session, Response
from services.export_service import ExportService
from routes.auth import login_required, admin_required

exports_bp = Blueprint('exports', __name__, url_prefix='/api/exports')
export_service = ExportService()

def make_csv_response(csv_content: str, filename: str) -> Response:
    """Wraps CSV string with UTF-8 BOM prefix and proper attachment headers."""
    bom = '\ufeff'
    response_content = (bom + csv_content).encode('utf-8')
    return Response(
        response_content,
        mimetype='text/csv; charset=utf-8',
        headers={
            'Content-Disposition': f'attachment; filename="{filename}"',
            'Content-Type': 'text/csv; charset=utf-8'
        }
    )

# =============================================================================
# 1. Student CSV Exports
# =============================================================================

@exports_bp.route('/student/recommendations/csv', methods=['GET'])
@login_required
def export_student_recommendations():
    """Exports active student's ranked internship recommendations."""
    try:
        user_id = session.get('user_id')
        csv_str = export_service.export_student_recommendations_csv(user_id)
        return make_csv_response(csv_str, f"InternAI_Recommendations_Student_{user_id}.csv")
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@exports_bp.route('/student/skill-gap/csv', methods=['GET'])
@login_required
def export_student_skill_gap():
    """Exports active student's historical skill gap analyses."""
    try:
        user_id = session.get('user_id')
        csv_str = export_service.export_student_skill_gap_csv(user_id)
        return make_csv_response(csv_str, f"InternAI_SkillGap_Student_{user_id}.csv")
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@exports_bp.route('/student/roadmap/csv', methods=['GET'])
@login_required
def export_student_roadmap():
    """Exports active student's learning roadmap modules and tasks."""
    try:
        user_id = session.get('user_id')
        csv_str = export_service.export_student_roadmap_csv(user_id)
        return make_csv_response(csv_str, f"InternAI_Roadmap_Student_{user_id}.csv")
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# =============================================================================
# 2. Administrator CSV Exports
# =============================================================================

@exports_bp.route('/admin/students/csv', methods=['GET'])
@admin_required
def export_admin_students():
    """Exports sanitized student directory. Sensitive credentials strictly excluded."""
    try:
        csv_str = export_service.export_admin_students_csv()
        return make_csv_response(csv_str, "InternAI_Students_Directory.csv")
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@exports_bp.route('/admin/internships/csv', methods=['GET'])
@admin_required
def export_admin_internships():
    """Exports complete internship catalog with required/preferred skills."""
    try:
        csv_str = export_service.export_admin_internships_csv()
        return make_csv_response(csv_str, "InternAI_Internships_Catalog.csv")
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
