"""
InternAI - Learning Roadmap Controller
Provides RESTful APIs for personalized roadmap generation, progression tracking, and lifecycle management.
"""

from flask import Blueprint, request, jsonify, session
from services import RoadmapService
from .auth import login_required

roadmap_bp = Blueprint('roadmap', __name__, url_prefix='/api/roadmap')
service = RoadmapService()

@roadmap_bp.route('/generate', methods=['POST'])
@login_required
def generate_roadmap():
    """
    POST /api/roadmap/generate
    Generates a personalized, prerequisite-aware learning roadmap
    based on the student's verified skills and Phase 7 skill gaps.
    Payload: { "internship_id": Optional[int] }
    """
    user_id = session.get('user_id')
    payload = request.get_json(silent=True) or {}
    internship_id = payload.get('internship_id')

    try:
        roadmap_dict = service.generate_and_save_roadmap(
            user_id=user_id,
            internship_id=internship_id
        )
        return jsonify({
            'success': True,
            'message': f"Roadmap generated successfully for {roadmap_dict.get('target_internship')}.",
            'roadmap': roadmap_dict
        }), 201
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': f"Roadmap generation failed: {str(e)}"}), 500


@roadmap_bp.route('', methods=['GET'])
@roadmap_bp.route('/', methods=['GET'])
@login_required
def get_user_roadmaps():
    """
    GET /api/roadmap
    Retrieves all roadmaps created for the authenticated student.
    """
    user_id = session.get('user_id')
    try:
        roadmaps = service.get_user_roadmaps(user_id=user_id)
        return jsonify({
            'success': True,
            'total': len(roadmaps),
            'roadmaps': roadmaps
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve roadmaps: {str(e)}"}), 500


@roadmap_bp.route('/<int:roadmap_id>', methods=['GET'])
@login_required
def get_roadmap_by_id(roadmap_id):
    """
    GET /api/roadmap/{roadmap_id}
    Retrieves a specific roadmap with its full ordered modules and learning resources.
    """
    user_id = session.get('user_id')
    try:
        roadmap_dict = service.get_roadmap_by_id(user_id=user_id, roadmap_id=roadmap_id)
        return jsonify({
            'success': True,
            'roadmap': roadmap_dict
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'error': str(pe)}), 403
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve roadmap: {str(e)}"}), 500


@roadmap_bp.route('/items/<int:item_id>/status', methods=['PATCH', 'POST'])
@login_required
def update_item_status(item_id):
    """
    PATCH /api/roadmap/items/{item_id}/status
    Updates the learning status of a module ('Pending', 'In Progress', 'Completed').
    Payload: { "status": "In Progress" }
    """
    user_id = session.get('user_id')
    payload = request.get_json(silent=True) or {}
    status = payload.get('status') or request.args.get('status')

    if not status:
        return jsonify({
            'success': False,
            'error': "Missing 'status' field. Must be 'Pending', 'In Progress', or 'Completed'."
        }), 400

    try:
        result = service.update_module_status(
            user_id=user_id,
            module_id=item_id,
            status=status
        )
        return jsonify({
            'success': True,
            'message': f"Module status updated to '{status}'.",
            'module': result['module'],
            'roadmap': result['roadmap']
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 400
    except PermissionError as pe:
        return jsonify({'success': False, 'error': str(pe)}), 403
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to update module status: {str(e)}"}), 500


@roadmap_bp.route('/<int:roadmap_id>', methods=['DELETE'])
@login_required
def delete_roadmap(roadmap_id):
    """
    DELETE /api/roadmap/{roadmap_id}
    Deletes a roadmap owned by the authenticated student.
    """
    user_id = session.get('user_id')
    try:
        service.delete_roadmap(user_id=user_id, roadmap_id=roadmap_id)
        return jsonify({
            'success': True,
            'message': f"Roadmap #{roadmap_id} deleted successfully."
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except PermissionError as pe:
        return jsonify({'success': False, 'error': str(pe)}), 403
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to delete roadmap: {str(e)}"}), 500
