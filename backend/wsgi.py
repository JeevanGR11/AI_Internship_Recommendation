"""
InternAI - WSGI Production Entrypoint
Used by production WSGI HTTP servers such as Gunicorn or uWSGI:
    gunicorn --workers 4 --bind 0.0.0.0:5000 wsgi:app
"""

import os
import sys

# Ensure backend directory is in python path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from app import create_app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
