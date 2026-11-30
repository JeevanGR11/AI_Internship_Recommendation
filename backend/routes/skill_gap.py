"""
InternAI - Skill Gap Analysis Controller
Provides RESTful APIs for student skill gap evaluation, coverage metrics, and gap summaries.
"""

from flask import Blueprint, request, jsonify, session
from services import SkillGapService
from .auth import login_required

skill_gap_bp = Blueprint('skill_gap', __name__, url_prefix='/api/skill-gap')
service = SkillGapService()

@skill_gap_bp.route('/overview', methods=['GET'])
@login_required
def get_overview():
    """
    GET /api/skill-gap/overview
    Returns aggregate skill gap overview: total required skills, matched skills,
    missing skills, and coverage percentage.
    """
    user_id = session.get('user_id')
    try:
        overview = service.get_skill_gap_overview(user_id=user_id)
        return jsonify({
            'success': True,
            'overview': overview
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve overview: {str(e)}"}), 500


@skill_gap_bp.route('/internship/<int:internship_id>', methods=['GET'])
@login_required
def get_internship_gap(internship_id):
    """
    GET /api/skill-gap/internship/{internship_id}
    Retrieves skill gap analysis for a specific target internship.
    """
    user_id = session.get('user_id')
    try:
        report = service.analyze_skill_gap(user_id=user_id, internship_id=internship_id)
        return jsonify({
            'success': True,
            'report': report
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve gap analysis: {str(e)}"}), 500


@skill_gap_bp.route('/analyze', methods=['POST'])
@login_required
def trigger_analysis():
    """
    POST /api/skill-gap/analyze
    Analyzes skill gaps against an internship.
    Payload: { "internship_id": int }
    """
    user_id = session.get('user_id')
    payload = request.get_json(silent=True) or {}
    internship_id = payload.get('internship_id')

    if not internship_id:
        return jsonify({'success': False, 'error': "Missing required field 'internship_id'."}), 400

    try:
        report = service.analyze_skill_gap(user_id=user_id, internship_id=int(internship_id))
        return jsonify({
            'success': True,
            'message': 'Skill gap analysis completed successfully.',
            'report': report
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': f"Skill gap evaluation failed: {str(e)}"}), 500


@skill_gap_bp.route('/history', methods=['GET'])
@login_required
def get_history():
    """
    GET /api/skill-gap/history
    Returns past skill gap analysis records for the authenticated student.
    """
    user_id = session.get('user_id')
    try:
        history = service.get_analysis_history(user_id=user_id)
        return jsonify({
            'success': True,
            'total': len(history),
            'history': history
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve analysis history: {str(e)}"}), 500


@skill_gap_bp.route('/priority-skills', methods=['GET'])
@login_required
def get_priority_skills():
    """
    GET /api/skill-gap/priority-skills
    Returns candidate's prioritized missing skills categorized into High, Medium, Low priority.
    """
    user_id = session.get('user_id')
    try:
        priorities = service.get_priority_skills(user_id=user_id)
        return jsonify({
            'success': True,
            'total': len(priorities),
            'priority_skills': priorities
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve priority skills: {str(e)}"}), 500


@skill_gap_bp.route('/report/<int:internship_id>', methods=['GET'])
@login_required
def get_printable_report(internship_id):
    """
    GET /api/skill-gap/report/{internship_id}
    Retrieves full printable diagnostic report structure.
    """
    user_id = session.get('user_id')
    try:
        report_data = service.get_printable_report(user_id=user_id, internship_id=internship_id)
        return jsonify({
            'success': True,
            'report_data': report_data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to generate printable report: {str(e)}"}), 500


# Backward-compatible routes
@skill_gap_bp.route('/internships', methods=['GET'])
@login_required
def get_available_internships():
    user_id = session.get('user_id')
    try:
        internships = service.get_available_internships(user_id=user_id)
        return jsonify({
            'success': True,
            'total': len(internships),
            'internships': internships
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve internships: {str(e)}"}), 500


@skill_gap_bp.route('/analyze/<int:internship_id>', methods=['GET', 'POST'])
@login_required
def analyze_skill_gap_legacy(internship_id):
    user_id = session.get('user_id')
    try:
        report = service.analyze_skill_gap(user_id=user_id, internship_id=internship_id)
        return jsonify({
            'success': True,
            'report': report
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': f"Skill gap evaluation failed: {str(e)}"}), 500


@skill_gap_bp.route('/summary', methods=['GET'])
@login_required
def get_skill_gap_summary():
    user_id = session.get('user_id')
    try:
        summary = service.get_skill_gap_summary(user_id=user_id)
        return jsonify({
            'success': True,
            'summary': summary
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve skill gap summary: {str(e)}"}), 500
