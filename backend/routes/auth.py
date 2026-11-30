import re
from functools import wraps
from flask import Blueprint, request, jsonify, session
from models import db, User

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$')

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({
                'success': False,
                'authenticated': False,
                'error': 'Authentication required. Please log in.'
            }), 401
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({
                'success': False,
                'authenticated': False,
                'error': 'Authentication required. Please log in as an administrator.'
            }), 401

        user_role = session.get('role') or session.get('user_role')
        if not user_role:
            user = db.session.get(User, session.get('user_id'))
            user_role = user.role if user else 'student'

        if user_role != 'admin':
            return jsonify({
                'success': False,
                'error': 'Access denied. Administrator privileges required.'
            }), 403
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route('/register', methods=['POST'])
def register():
    """
    POST /api/auth/register
    Registers a new student account with full validation and duplicate email check.
    Newly registered accounts are always assigned role='student'.
    """
    data = request.get_json() or {}
    
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip().lower()
    mobile = data.get('mobile', '').strip()
    college = data.get('college', '').strip()
    degree = data.get('degree', '').strip()
    department = data.get('department', '').strip()
    semester = data.get('semester', '').strip()
    password = data.get('password', '')
    confirm_password = data.get('confirm_password', '')

    # 1. Validation checks
    if not full_name:
        return jsonify({'success': False, 'error': 'Full Name is required.'}), 400

    if not email:
        return jsonify({'success': False, 'error': 'Email address is required.'}), 400

    if not EMAIL_REGEX.match(email):
        return jsonify({'success': False, 'error': 'Please provide a valid email address.'}), 400

    if not password:
        return jsonify({'success': False, 'error': 'Password is required.'}), 400

    if len(password) < 6:
        return jsonify({'success': False, 'error': 'Password must be at least 6 characters long.'}), 400

    if password != confirm_password:
        return jsonify({'success': False, 'error': 'Passwords do not match.'}), 400

    # 2. Check for duplicate email
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({
            'success': False, 
            'error': 'An account with this email address already exists. Please log in.'
        }), 409

    # 3. Create new student user (Always 'student' role)
    try:
        new_user = User(
            full_name=full_name,
            email=email,
            mobile=mobile,
            college=college,
            degree=degree,
            department=department,
            semester=semester,
            role='student',
            is_active=True
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        # Initialize session for automatic login upon registration
        session.clear()
        session['user_id'] = new_user.id
        session['user_email'] = new_user.email
        session['user_role'] = new_user.role
        session['role'] = new_user.role

        return jsonify({
            'success': True,
            'message': 'Account registered successfully! Welcome to InternAI.',
            'user': new_user.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': f'Registration failed: {str(e)}'}), 500


@auth_bp.route('/login', methods=['POST'])
def login():
    """
    POST /api/auth/login
    Authenticates registered students and admins, creates secure session.
    """
    data = request.get_json() or {}

    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    remember_me = bool(data.get('remember_me', False))

    if not email or not password:
        return jsonify({'success': False, 'error': 'Username or email address and password are required.'}), 400

    # Match by exact email or demo username alias
    if email in ['demo', 'demo@internai.local', 'demo@internai.edu']:
        user = User.query.filter(
            (User.email == 'demo') | 
            (User.email == 'demo@internai.local') | 
            (User.email == 'demo@internai.edu')
        ).first()
    else:
        user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({'success': False, 'error': 'Invalid email address or password.'}), 401

    if user.is_active is False:
        return jsonify({'success': False, 'error': 'Account has been deactivated. Please contact administration.'}), 403

    # Initialize session
    session.clear()
    session['user_id'] = user.id
    session['user_email'] = user.email
    session['user_role'] = user.role
    session['role'] = user.role
    
    if remember_me:
        session.permanent = True

    return jsonify({
        'success': True,
        'message': f'Welcome back, {user.full_name}!',
        'user': user.to_dict()
    }), 200


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """
    POST /api/auth/logout
    Clears current session and terminates authentication.
    """
    session.clear()
    return jsonify({
        'success': True,
        'message': 'Logged out successfully.'
    }), 200


@auth_bp.route('/me', methods=['GET'])
def get_current_user():
    """
    GET /api/auth/me
    Retrieves the currently authenticated user's profile details.
    """
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({
            'success': False,
            'authenticated': False,
            'error': 'Not authenticated'
        }), 401

    user = db.session.get(User, user_id)
    if not user:
        session.clear()
        return jsonify({
            'success': False,
            'authenticated': False,
            'error': 'User session expired or user not found'
        }), 401

    return jsonify({
        'success': True,
        'authenticated': True,
        'user': user.to_dict()
    }), 200
