"""
InternAI - PDF Reports Blueprint & Endpoints
Generates and serves professional ReportLab PDF downloads for students and admins.
"""

from flask import Blueprint, request, jsonify, session, send_file
from services.pdf_report_service import PDFReportService
from routes.auth import login_required, admin_required

reports_bp = Blueprint('reports', __name__, url_prefix='/api/reports')
pdf_service = PDFReportService()

@reports_bp.route('/student/performance/pdf', methods=['GET'])
@login_required
def download_student_performance_pdf():
    """Generates and downloads student academic and skill performance PDF report."""
    try:
        user_id = session.get('user_id')
        pdf_buffer = pdf_service.generate_student_performance_report(user_id)
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"InternAI_Performance_Report_Student_{user_id}.pdf"
        )
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reports_bp.route('/student/recommendations/pdf', methods=['GET'])
@login_required
def download_recommendations_pdf():
    """Generates and downloads student internship recommendations PDF report."""
    try:
        user_id = session.get('user_id')
        pdf_buffer = pdf_service.generate_recommendations_report(user_id)
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"InternAI_Recommendations_Report_Student_{user_id}.pdf"
        )
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reports_bp.route('/student/skill-gap/pdf', methods=['GET'])
@login_required
def download_skill_gap_pdf():
    """Generates and downloads skill gap readiness PDF report for target internship."""
    try:
        user_id = session.get('user_id')
        internship_id = request.args.get('internship_id', type=int)
        pdf_buffer = pdf_service.generate_skill_gap_report(user_id, internship_id)
        target_suffix = f"_Internship_{internship_id}" if internship_id else ""
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"InternAI_SkillGap_Report_Student_{user_id}{target_suffix}.pdf"
        )
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reports_bp.route('/student/roadmap/pdf', methods=['GET'])
@login_required
def download_roadmap_pdf():
    """Generates and downloads personalized AI learning roadmap PDF report."""
    try:
        user_id = session.get('user_id')
        roadmap_id = request.args.get('roadmap_id', type=int)
        pdf_buffer = pdf_service.generate_roadmap_report(user_id, roadmap_id)
        rm_suffix = f"_Roadmap_{roadmap_id}" if roadmap_id else ""
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"InternAI_Roadmap_Report_Student_{user_id}{rm_suffix}.pdf"
        )
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reports_bp.route('/admin/analytics/pdf', methods=['GET'])
@admin_required
def download_admin_analytics_pdf():
    """Generates and downloads platform-wide administrative analytics PDF report."""
    try:
        days_filter = request.args.get('days')
        pdf_buffer = pdf_service.generate_admin_analytics_report(days_filter)
        filter_suffix = f"_{days_filter}d" if days_filter and days_filter.isdigit() else "_AllTime"
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f"InternAI_Executive_Platform_Report{filter_suffix}.pdf"
        )
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
