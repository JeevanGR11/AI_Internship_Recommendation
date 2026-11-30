import os
import uuid
from flask import Blueprint, request, jsonify, session, current_app
from werkzeug.utils import secure_filename
from models import db, User, ResumeRecord, Skill, StudentSkill
from ml.resume_parser import ResumeParser
from ml.skill_extractor import SkillExtractor
from .auth import login_required

resume_bp = Blueprint('resume', __name__, url_prefix='/api/resume')

ALLOWED_EXTENSIONS = {'pdf'}
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

def is_allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def format_file_size(bytes_size):
    if bytes_size < 1024:
        return f"{bytes_size} B"
    elif bytes_size < 1024 * 1024:
        return f"{round(bytes_size / 1024, 1)} KB"
    else:
        return f"{round(bytes_size / (1024 * 1024), 2)} MB"

@resume_bp.route('', methods=['GET'])
@login_required
def get_current_resume():
    """
    GET /api/resume
    Returns the student's active uploaded resume metadata and extracted skills.
    """
    user_id = session.get('user_id')
    resume = ResumeRecord.query.filter_by(user_id=user_id).order_by(ResumeRecord.created_at.desc()).first()

    if not resume:
        return jsonify({
            'success': True,
            'has_resume': False,
            'resume': None
        }), 200

    file_size_str = "Unknown"
    if os.path.exists(resume.file_path):
        size_bytes = os.path.getsize(resume.file_path)
        file_size_str = format_file_size(size_bytes)

    extracted_skills = resume.get_skills()

    return jsonify({
        'success': True,
        'has_resume': True,
        'resume': {
            'id': resume.id,
            'filename': resume.filename,
            'file_size': file_size_str,
            'uploaded_at': resume.created_at.isoformat() if resume.created_at else None,
            'extracted_skills': extracted_skills,
            'skills_count': len(extracted_skills),
            'text_preview': resume.extracted_text[:400] + '...' if resume.extracted_text and len(resume.extracted_text) > 400 else (resume.extracted_text or '')
        }
    }), 200


@resume_bp.route('/upload', methods=['POST'])
@login_required
def upload_resume():
    """
    POST /api/resume/upload
    Handles secure multipart PDF upload, validates PDF magic header, extracts text via pdfplumber,
    runs NLP skill extraction, and stores records in MySQL.
    """
    user_id = session.get('user_id')
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({'success': False, 'error': 'User not found.'}), 404

    if 'resume' not in request.files:
        return jsonify({'success': False, 'error': 'No resume file provided in the request.'}), 400

    file = request.files['resume']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected for upload.'}), 400

    if not is_allowed_file(file.filename):
        return jsonify({'success': False, 'error': 'Invalid file format. Only PDF files (.pdf) are supported.'}), 400

    # Read initial bytes to validate PDF magic number (%PDF-)
    header = file.read(5)
    file.seek(0)
    if not header.startswith(b'%PDF-'):
        return jsonify({'success': False, 'error': 'Corrupt or invalid PDF file header.'}), 400

    # Ensure upload directory exists
    upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)

    # Generate secure unique filename
    original_name = secure_filename(file.filename)
    unique_prefix = uuid.uuid4().hex[:12]
    stored_filename = f"user_{user_id}_{unique_prefix}_{original_name}"
    save_path = os.path.join(upload_dir, stored_filename)

    # Save to disk
    file.save(save_path)
    file_size_bytes = os.path.getsize(save_path)

    if file_size_bytes > MAX_FILE_SIZE_BYTES:
        os.remove(save_path)
        return jsonify({'success': False, 'error': 'File exceeds maximum limit of 10 MB.'}), 400

    # Extract text using pdfplumber
    extracted_text = ""
    try:
        parser = ResumeParser(save_path)
        extracted_text = parser.extract_text()
    except Exception as e:
        print(f"[ResumeParser] PDF parsing warning: {e}")

    # Extract skills using advanced NLP SkillExtractor
    all_skills_db = Skill.query.all()
    skill_names = [s.name for s in all_skills_db]
    extractor = SkillExtractor(skills_catalog=skill_names)
    detailed_analysis = extractor.extract_detailed_skills(extracted_text)
    detected_skills = [item['name'] for item in detailed_analysis['skills']]

    # Create / update ResumeRecord
    resume_rec = ResumeRecord(
        user_id=user.id,
        filename=original_name,
        file_path=save_path,
        extracted_text=extracted_text
    )
    resume_rec.set_skills(detected_skills)
    db.session.add(resume_rec)

    # Auto-link extracted skills to student_skills profile with domain categories
    for skill_item in detailed_analysis['skills']:
        s_name = skill_item['name']
        s_cat = skill_item['category']
        skill_obj = Skill.query.filter(Skill.name.ilike(s_name)).first()
        if not skill_obj:
            skill_obj = Skill(name=s_name, category=s_cat)
            db.session.add(skill_obj)
            db.session.flush()

        existing_link = StudentSkill.query.filter_by(user_id=user.id, skill_id=skill_obj.id).first()
        if not existing_link:
            new_ss = StudentSkill(
                user_id=user.id,
                skill_id=skill_obj.id,
                source='resume_extracted',
                proficiency='intermediate'
            )
            db.session.add(new_ss)

    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'Resume uploaded and processed successfully! {len(detected_skills)} skills detected.',
        'resume': {
            'id': resume_rec.id,
            'filename': original_name,
            'file_size': format_file_size(file_size_bytes),
            'extracted_skills': detected_skills,
            'detailed_skills': detailed_analysis['skills'],
            'categories': detailed_analysis['categories'],
            'skills_count': len(detected_skills)
        }
    }), 201


@resume_bp.route('', methods=['DELETE'])
@login_required
def delete_resume():
    """
    DELETE /api/resume
    Deletes the student's active resume file and database record.
    """
    user_id = session.get('user_id')
    resumes = ResumeRecord.query.filter_by(user_id=user_id).all()

    if not resumes:
        return jsonify({'success': False, 'error': 'No resume found to delete.'}), 404

    for rec in resumes:
        if os.path.exists(rec.file_path):
            try:
                os.remove(rec.file_path)
            except Exception as e:
                print(f"[DeleteResume] Error removing file: {e}")
        db.session.delete(rec)

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Resume deleted successfully from your profile.'
    }), 200


@resume_bp.route('/analyze', methods=['POST'])
@login_required
def reanalyze_resume():
    """
    POST /api/resume/analyze
    Runs an on-demand re-extraction of text and skills from the student's uploaded resume.
    """
    user_id = session.get('user_id')
    resume = ResumeRecord.query.filter_by(user_id=user_id).order_by(ResumeRecord.created_at.desc()).first()

    if not resume or not os.path.exists(resume.file_path):
        return jsonify({'success': False, 'error': 'No uploaded resume found to analyze.'}), 404

    # Reparse
    parser = ResumeParser(resume.file_path)
    extracted_text = parser.extract_text()
    resume.extracted_text = extracted_text

    all_skills_db = Skill.query.all()
    skill_names = [s.name for s in all_skills_db]
    extractor = SkillExtractor(skills_catalog=skill_names)
    detailed_analysis = extractor.extract_detailed_skills(extracted_text)
    detected_skills = [item['name'] for item in detailed_analysis['skills']]

    resume.set_skills(detected_skills)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'Analysis completed. {len(detected_skills)} technical competencies identified.',
        'extracted_skills': detected_skills,
        'detailed_skills': detailed_analysis['skills'],
        'categories': detailed_analysis['categories'],
        'skills_count': len(detected_skills)
    }), 200
