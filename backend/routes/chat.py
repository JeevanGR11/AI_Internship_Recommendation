"""
InternAI - Chatbot REST Blueprint & Endpoints
Exposes authenticated chat conversation management and contextual advisory message dispatching
for the InternAI Career Assistant.
"""

from flask import Blueprint, request, jsonify, session
from services.career_assistant_service import CareerAssistantService
from routes.auth import login_required

chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')
assistant_service = CareerAssistantService()

@chat_bp.route('/message', methods=['POST'])
@login_required
def send_message():
    """
    POST /api/chat/message
    Sends user query to Career Assistant and receives grounded advisory response.
    Payload: { "message": "...", "conversation_id": optional int }
    """
    try:
        user_id = session.get('user_id')
        data = request.get_json() or {}
        message_text = data.get('message', '').strip()
        conversation_id = data.get('conversation_id')
        if conversation_id is not None:
            try:
                conversation_id = int(conversation_id)
            except (ValueError, TypeError):
                conversation_id = None

        if not message_text:
            return jsonify({'success': False, 'error': 'Message content cannot be empty.'}), 400

        result = assistant_service.process_student_message(
            user_id=user_id,
            message_text=message_text,
            conversation_id=conversation_id
        )
        return jsonify({
            'success': True,
            **result
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/conversations', methods=['POST'])
@login_required
def create_conversation():
    """
    POST /api/chat/conversations
    Starts a new conversation thread.
    Payload: { "title": optional str }
    """
    try:
        user_id = session.get('user_id')
        data = request.get_json() or {}
        title = data.get('title')
        conv = assistant_service.create_conversation(user_id=user_id, title=title)
        return jsonify({
            'success': True,
            'message': 'Conversation created successfully',
            'conversation': conv
        }), 201
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/conversations', methods=['GET'])
@login_required
def list_conversations():
    """
    GET /api/chat/conversations
    Lists all conversation threads belonging to the logged-in student.
    """
    try:
        user_id = session.get('user_id')
        convs = assistant_service.get_user_conversations(user_id)
        return jsonify({
            'success': True,
            'conversations': convs
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/conversations/<int:conversation_id>', methods=['GET'])
@login_required
def get_conversation(conversation_id):
    """
    GET /api/chat/conversations/<id>
    Retrieves full message history for a conversation owned by the student.
    """
    try:
        user_id = session.get('user_id')
        data = assistant_service.get_conversation_messages(user_id, conversation_id)
        return jsonify({
            'success': True,
            'conversation': data
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@chat_bp.route('/conversations/<int:conversation_id>', methods=['DELETE'])
@login_required
def delete_conversation(conversation_id):
    """
    DELETE /api/chat/conversations/<id>
    Deletes a conversation thread and cascades its messages.
    """
    try:
        user_id = session.get('user_id')
        assistant_service.delete_conversation(user_id, conversation_id)
        return jsonify({
            'success': True,
            'message': 'Conversation deleted successfully'
        }), 200
    except ValueError as ve:
        return jsonify({'success': False, 'error': str(ve)}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500
