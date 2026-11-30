from flask import Blueprint, request, jsonify, session
from models import db, User, StudentProfile, Skill, StudentSkill, ResumeRecord
from .auth import login_required

profile_bp = Blueprint('profile', __name__, url_prefix='/api')

@profile_bp.route('/profile', methods=['GET'])
@login_required
def get_student_profile():
    """
    GET /api/profile
    Fetches the logged-in student's complete personal, academic, professional, and skills profile.
    """
    user_id = session.get('user_id')
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'success': False, 'error': 'User not found.'}), 404

    # Ensure profile record exists
    if not user.profile:
        new_profile = StudentProfile(
            user_id=user.id,
            university=user.college,
            major=user.department,
            graduation_year=2026,
            career_interest='Machine Learning & Data Science',
            preferred_domain='Artificial Intelligence',
            experience_level='Student / Fresher',
            bio='Enthusiastic computer science student aiming for high-impact internship roles.'
        )
        db.session.add(new_profile)
        db.session.commit()

    # Get student skills with details
    skills_list = []
    for ss in user.skills:
        if ss.skill:
            skills_list.append({
                'student_skill_id': ss.id,
                'skill_id': ss.skill.id,
                'name': ss.skill.name,
                'category': ss.skill.category,
                'proficiency': ss.proficiency or 'intermediate',
                'source': ss.source or 'manual'
            })

    # Latest resume record
    latest_resume = ResumeRecord.query.filter_by(user_id=user.id).order_by(ResumeRecord.created_at.desc()).first()
    resume_data = latest_resume.to_dict() if latest_resume else None

    response_data = {
        'success': True,
        'user': user.to_dict(),
        'profile': user.profile.to_dict(),
        'skills': skills_list,
        'resume': resume_data
    }
    return jsonify(response_data), 200


@profile_bp.route('/profile', methods=['PUT', 'POST'])
@login_required
def update_student_profile():
    """
    PUT /api/profile
    Updates personal, academic, and professional information for the authenticated student.
    """
    user_id = session.get('user_id')
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'success': False, 'error': 'User not found.'}), 404

    data = request.get_json() or {}

    # Update User academic & personal fields
    if 'full_name' in data and data['full_name'].strip():
        user.full_name = data['full_name'].strip()
    if 'mobile' in data:
        user.mobile = data['mobile'].strip()
    if 'college' in data:
        user.college = data['college'].strip()
    if 'degree' in data:
        user.degree = data['degree'].strip()
    if 'department' in data:
        user.department = data['department'].strip()
    if 'semester' in data:
        user.semester = data['semester'].strip()

    # Ensure profile object exists
    if not user.profile:
        user.profile = StudentProfile(user_id=user.id)
        db.session.add(user.profile)

    # Update Profile fields
    if 'university' in data:
        user.profile.university = data['university'].strip()
    elif user.college:
        user.profile.university = user.college

    if 'major' in data:
        user.profile.major = data['major'].strip()
    elif user.department:
        user.profile.major = user.department

    if 'graduation_year' in data and data['graduation_year']:
        try:
            user.profile.graduation_year = int(data['graduation_year'])
        except (ValueError, TypeError):
            pass

    if 'gpa' in data and data['gpa'] is not None and str(data['gpa']).strip():
        try:
            user.profile.gpa = float(data['gpa'])
        except (ValueError, TypeError):
            pass

    if 'career_interest' in data:
        user.profile.career_interest = data['career_interest'].strip()
    if 'preferred_domain' in data:
        user.profile.preferred_domain = data['preferred_domain'].strip()
    if 'experience_level' in data:
        user.profile.experience_level = data['experience_level'].strip()
    if 'github_url' in data:
        user.profile.github_url = data['github_url'].strip()
    if 'linkedin_url' in data:
        user.profile.linkedin_url = data['linkedin_url'].strip()
    if 'portfolio_url' in data:
        user.profile.portfolio_url = data['portfolio_url'].strip()
    if 'bio' in data:
        user.profile.bio = data['bio'].strip()
    if 'target_role' in data:
        user.profile.target_role = data['target_role'].strip()

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Profile details saved successfully!',
        'user': user.to_dict(),
        'profile': user.profile.to_dict()
    }), 200


@profile_bp.route('/skills', methods=['GET'])
def get_skills_catalog():
    """
    GET /api/skills
    Retrieves all available skills in taxonomy grouped by categories.
    """
    skills = Skill.query.order_by(Skill.category, Skill.name).all()
    categories = {}
    flat_list = []
    
    for s in skills:
        cat = s.category or 'General Technical'
        if cat not in categories:
            categories[cat] = []
        item = s.to_dict()
        categories[cat].append(item)
        flat_list.append(item)

    return jsonify({
        'success': True,
        'categories': categories,
        'skills': flat_list,
        'total': len(flat_list)
    }), 200


@profile_bp.route('/profile/skills', methods=['POST'])
@login_required
def add_student_skill():
    """
    POST /api/profile/skills
    Adds a technical skill to the student profile with proficiency rating.
    Payload: { "skill_id": 1, "skill_name": "Python", "category": "Programming Language", "proficiency": "advanced" }
    """
    user_id = session.get('user_id')
    data = request.get_json() or {}

    skill_id = data.get('skill_id')
    skill_name = data.get('skill_name', '').strip()
    category = data.get('category', 'Technical Skills').strip()
    proficiency = data.get('proficiency', 'intermediate').strip().lower()

    if proficiency not in ['beginner', 'intermediate', 'advanced']:
        proficiency = 'intermediate'

    # Resolve skill object
    skill_obj = None
    if skill_id:
        skill_obj = db.session.get(Skill, skill_id)
    elif skill_name:
        skill_obj = Skill.query.filter(Skill.name.ilike(skill_name)).first()
        if not skill_obj:
            skill_obj = Skill(name=skill_name.title(), category=category)
            db.session.add(skill_obj)
            db.session.flush()

    if not skill_obj:
        return jsonify({'success': False, 'error': 'Valid skill ID or skill name is required.'}), 400

    # Check if student already has this skill
    existing_link = StudentSkill.query.filter_by(user_id=user_id, skill_id=skill_obj.id).first()
    if existing_link:
        existing_link.proficiency = proficiency
        existing_link.source = 'manual'
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f"Updated {skill_obj.name} proficiency to {proficiency}.",
            'skill': existing_link.to_dict()
        }), 200

    new_link = StudentSkill(
        user_id=user_id,
        skill_id=skill_obj.id,
        proficiency=proficiency,
        source='manual'
    )
    db.session.add(new_link)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f"Added {skill_obj.name} to your skills profile.",
        'skill': new_link.to_dict()
    }), 201


@profile_bp.route('/profile/skills/<int:skill_id>', methods=['DELETE'])
@login_required
def remove_student_skill(skill_id):
    """
    DELETE /api/profile/skills/<int:skill_id>
    Removes a technical skill from the authenticated student's profile.
    """
    user_id = session.get('user_id')
    link = StudentSkill.query.filter_by(user_id=user_id, skill_id=skill_id).first()
    if not link:
        # Also check if passed ID is the student_skills table primary key
        link = StudentSkill.query.filter_by(user_id=user_id, id=skill_id).first()

    if not link:
        return jsonify({'success': False, 'error': 'Skill not found in your profile.'}), 404

    skill_name = link.skill.name if link.skill else "Skill"
    db.session.delete(link)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f"Removed {skill_name} from your profile."
    }), 200
