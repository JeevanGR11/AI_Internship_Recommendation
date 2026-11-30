"""
InternAI - Chat Conversation and Message Models
Provides persistent multi-tenant chat conversation threads and contextual message history
for the InternAI Career Assistant.
"""

from datetime import datetime, timezone
import json
from .database import db

def utc_now():
    return datetime.now(timezone.utc)

class ChatConversation(db.Model):
    __tablename__ = 'chat_conversations'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(200), default='New Career Consultation', nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now)

    # Relationships
    messages = db.relationship(
        'ChatMessage',
        backref='conversation',
        cascade='all, delete-orphan',
        order_by='ChatMessage.created_at.asc()'
    )
    user = db.relationship('User', backref='conversations')

    def to_dict(self, include_messages=False):
        last_msg = self.messages[-1] if self.messages else None
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'message_count': len(self.messages),
            'last_message': last_msg.content[:80] + '...' if (last_msg and len(last_msg.content) > 80) else (last_msg.content if last_msg else None),
            'last_message_at': last_msg.created_at.isoformat() if last_msg and last_msg.created_at else (self.updated_at.isoformat() if self.updated_at else None),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
        if include_messages:
            data['messages'] = [m.to_dict() for m in self.messages]
        return data

    def __repr__(self):
        return f"<ChatConversation #{self.id} User:{self.user_id} '{self.title}'>"


class ChatMessage(db.Model):
    __tablename__ = 'chat_messages'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey('chat_conversations.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = db.Column(db.Text, nullable=False)
    intent = db.Column(db.String(50), nullable=True)  # detected user intent
    metadata_json = db.Column(db.Text, nullable=True)  # JSON metadata: quick suggestions, sources, model tag
    created_at = db.Column(db.DateTime, default=utc_now)

    def set_metadata(self, meta_dict):
        if isinstance(meta_dict, dict):
            self.metadata_json = json.dumps(meta_dict)
        else:
            self.metadata_json = None

    def get_metadata(self):
        if not self.metadata_json:
            return {}
        try:
            return json.loads(self.metadata_json)
        except Exception:
            return {}

    def to_dict(self):
        return {
            'id': self.id,
            'conversation_id': self.conversation_id,
            'user_id': self.user_id,
            'role': self.role,
            'content': self.content,
            'intent': self.intent,
            'metadata': self.get_metadata(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def __repr__(self):
        return f"<ChatMessage #{self.id} Role:{self.role} in Conv:{self.conversation_id}>"
