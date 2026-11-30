from flask import Blueprint, request, jsonify, session
from services import RecommendationService
from .auth import login_required

recommendations_bp = Blueprint('recommendations', __name__, url_prefix='/api/recommendations')
service = RecommendationService()

@recommendations_bp.route('/generate', methods=['POST'])
@login_required
def generate_recommendations():
    """
    POST /api/recommendations/generate
    Runs the full ML recommendation pipeline for the authenticated student
    and persists ranked matches into MySQL.
    """
    user_id = session.get('user_id')
    filters = request.get_json() or {}

    try:
        results = service.generate_and_save_recommendations(user_id=user_id, filters=filters)
        return jsonify({
            'success': True,
            'message': f"Generated {len(results)} ML-ranked internship recommendations.",
            'total': len(results),
            'recommendations': results
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Recommendation failed: {str(e)}"}), 500


@recommendations_bp.route('', methods=['GET'])
@login_required
def get_recommendations():
    """
    GET /api/recommendations
    Fetches the student's personalized recommendations with query parameter filters.
    Query params: search, domain, location, type, min_score, sort_by
    """
    user_id = session.get('user_id')
    
    filters = {
        'search_query': request.args.get('search', '').strip(),
        'domain': request.args.get('domain', '').strip(),
        'location': request.args.get('location', '').strip(),
        'type': request.args.get('type', '').strip(),
        'sort_by': request.args.get('sort_by', 'score_desc')
    }

    try:
        min_score = float(request.args.get('min_score', 0.0))
        filters['min_score'] = min_score
    except ValueError:
        filters['min_score'] = 0.0

    try:
        results = service.get_user_recommendations(user_id=user_id, filters=filters)
        top_match = results[0]['match_score'] if results else 0.0

        return jsonify({
            'success': True,
            'total': len(results),
            'top_match_score': top_match,
            'recommendations': results
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': f"Failed to retrieve recommendations: {str(e)}"}), 500


@recommendations_bp.route('/<int:rec_id>', methods=['GET'])
@login_required
def get_single_recommendation(rec_id):
    """
    GET /api/recommendations/{id}
    Retrieves full details for a specific recommendation or internship ID.
    """
    user_id = session.get('user_id')
    rec = service.get_recommendation_by_id(user_id=user_id, rec_id=rec_id)

    if not rec:
        return jsonify({'success': False, 'error': 'Recommendation not found.'}), 404

    return jsonify({
        'success': True,
        'recommendation': rec
    }), 200


@recommendations_bp.route('/<int:rec_id>/explanation', methods=['GET'])
@login_required
def get_recommendation_explanation(rec_id):
    """
    GET /api/recommendations/{id}/explanation
    Returns transparent mathematical breakdown and explanation for the match percentage.
    """
    user_id = session.get('user_id')
    rec = service.get_recommendation_by_id(user_id=user_id, rec_id=rec_id)

    if not rec:
        return jsonify({'success': False, 'error': 'Recommendation record not found.'}), 404

    return jsonify({
        'success': True,
        'internship_title': rec.get('internship', {}).get('title', ''),
        'company': rec.get('internship', {}).get('company', ''),
        'match_score': rec.get('match_score', 0.0),
        'similarity_score': rec.get('similarity_score', 0.0),
        'matched_skills': rec.get('matched_skills', []),
        'missing_skills': rec.get('missing_skills', []),
        'explanation': rec.get('explanation', '')
    }), 200


@recommendations_bp.route('/filters', methods=['GET'])
@login_required
def get_filters():
    """
    GET /api/recommendations/filters
    Returns available domains, locations, and internship types for frontend filter dropdowns.
    """
    try:
        filters_data = service.get_available_filters()
        return jsonify({
            'success': True,
            'filters': filters_data
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@recommendations_bp.route('', methods=['DELETE'])
@login_required
def clear_recommendations():
    """
    DELETE /api/recommendations
    Resets/clears the student's recommendation history to allow fresh regeneration.
    """
    user_id = session.get('user_id')
    deleted_count = service.clear_user_recommendations(user_id=user_id)
    return jsonify({
        'success': True,
        'message': f"Cleared {deleted_count} recommendation records."
    }), 200
