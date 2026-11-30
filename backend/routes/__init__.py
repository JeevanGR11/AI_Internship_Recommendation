from .auth import auth_bp, login_required, admin_required
from .profile import profile_bp
from .resume import resume_bp
from .recommendations import recommendations_bp
from .skill_gap import skill_gap_bp
from .roadmap import roadmap_bp
from .admin import admin_bp
from .analytics import analytics_bp
from .reports import reports_bp
from .exports import exports_bp
from .chat import chat_bp
from .applications import applications_bp
from .notifications import notifications_bp

__all__ = [
    'auth_bp',
    'login_required',
    'admin_required',
    'profile_bp',
    'resume_bp',
    'recommendations_bp',
    'skill_gap_bp',
    'roadmap_bp',
    'admin_bp',
    'analytics_bp',
    'reports_bp',
    'exports_bp',
    'chat_bp',
    'applications_bp',
    'notifications_bp'
]
