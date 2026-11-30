import os
import logging
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import get_config
from models import db
from routes import (
    auth_bp, profile_bp, resume_bp, recommendations_bp,
    skill_gap_bp, roadmap_bp, admin_bp, analytics_bp,
    reports_bp, exports_bp, chat_bp, applications_bp,
    notifications_bp
)
from scheduler import start_scheduler

def create_app(test_config=None):
    frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
    app = Flask(__name__, static_folder=frontend_dir, static_url_path='')
    
    # Configure logging
    log_level = logging.DEBUG if os.environ.get('FLASK_DEBUG') == '1' else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
    )

    # Load configuration
    config_class = get_config()
    app.config.from_object(config_class)

    if test_config:
        app.config.update(test_config)

    # CORS configuration
    CORS(app, supports_credentials=True)

    # Initialize SQLAlchemy database
    db.init_app(app)

    # Register all functional blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(recommendations_bp)
    app.register_blueprint(skill_gap_bp)
    app.register_blueprint(roadmap_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(exports_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(applications_bp)
    app.register_blueprint(notifications_bp)

    # Ensure uploads directory exists
    upload_dir = app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)

    # Initialize tables
    with app.app_context():
        db_type = 'MySQL' if 'mysql' in app.config['SQLALCHEMY_DATABASE_URI'] else 'SQLite'
        app.logger.info(f"[InternAI] Initializing database backend ({db_type})...")
        db.create_all()
        app.logger.info(f"[InternAI] Database initialized and tables ready ({db_type}).")

    # Start Background Notification Scheduler if not in testing mode
    if not app.config.get('TESTING'):
        try:
            start_scheduler(app, interval_seconds=app.config.get('SCHEDULER_INTERVAL_SECONDS', 300))
        except Exception as e:
            app.logger.warning(f"[InternAI] Background scheduler deferred: {e}")

    # Static routes
    @app.route('/')
    def serve_index():
        return send_from_directory(frontend_dir, 'dashboard.html')

    @app.route('/<path:filename>')
    def serve_frontend_page(filename):
        target_path = os.path.join(frontend_dir, filename)
        if os.path.exists(target_path):
            return send_from_directory(frontend_dir, filename)
        return send_from_directory(frontend_dir, 'dashboard.html')

    # Comprehensive Health Check Endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        db_status = 'connected'
        try:
            db.session.execute(db.text('SELECT 1'))
        except Exception as ex:
            db_status = f'error: {str(ex)}'

        db_engine = app.config['SQLALCHEMY_DATABASE_URI'].split('://')[0]
        upload_writable = os.access(upload_dir, os.W_OK)

        return jsonify({
            'status': 'healthy' if db_status == 'connected' else 'degraded',
            'system': 'InternAI Machine Learning Backend',
            'version': '1.0.0-final',
            'environment': os.environ.get('FLASK_ENV', 'development'),
            'database': {
                'engine': db_engine,
                'status': db_status
            },
            'storage': {
                'uploads_directory': upload_dir,
                'writable': upload_writable
            },
            'ml_engine': {
                'status': 'active',
                'algorithms': ['TF-IDF Vectorization', 'Cosine Similarity', 'Multi-criteria Weighted Ranking']
            },
            'phase': 'Phase 15 - Final Production & Verification Active'
        }), 200

    return app

if __name__ == '__main__':
    app = create_app()
    port = int(os.environ.get('PORT', 5000))
    print(f"InternAI Application starting on http://127.0.0.1:{port} ...")
    app.run(host='127.0.0.1', port=port, debug=app.config.get('DEBUG', False))
