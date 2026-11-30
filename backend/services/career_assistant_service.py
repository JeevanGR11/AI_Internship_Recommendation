"""
InternAI - AI Career Assistant Intelligence Service Layer
Provides contextual, student-grounded career advisory, internship recommendations,
skill-gap breakdowns, resume refinement, and interview preparation.
Supports:
1. LLM integration (Gemini / OpenAI) via environment variables if configured.
2. Robust, rule-based expert system fallback grounded in actual database records
   (strictly avoiding fabricated qualifications or hallucinated student skills).
"""

import os
import re
import json
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple

from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap, RoadmapModule,
    ChatConversation, ChatMessage
)

def utc_now():
    return datetime.now(timezone.utc)


class CareerAssistantService:

    # =========================================================================
    # 1. Student Context Construction
    # =========================================================================
    def get_student_context(self, user_id: int) -> Dict[str, Any]:
        """Gathers verified profile, skills, recommendations, gap analyses, and roadmaps."""
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        # Academic Profile
        prof = user.profile
        target_role = prof.target_role if prof and prof.target_role else "Software / ML Intern"
        cluster_name = prof.cluster_name if prof and prof.cluster_name else "Technology & Engineering"

        # Verified Skills
        skills_info = []
        verified_skill_names = set()
        for ss in user.skills:
            if ss.skill:
                verified_skill_names.add(ss.skill.name)
                skills_info.append({
                    'name': ss.skill.name,
                    'category': ss.skill.category or 'Technical',
                    'proficiency': ss.proficiency or 'intermediate'
                })

        # Top Recommendations
        recs = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).limit(3).all()
        recs_info = []
        for r in recs:
            if r.internship:
                recs_info.append({
                    'id': r.internship.id,
                    'title': r.internship.title,
                    'company': r.internship.company,
                    'domain': r.internship.domain or 'Software Dev',
                    'match_score': float(r.match_score) if r.match_score is not None else 0.0,
                    'stipend': r.internship.stipend or 'Unpaid',
                    'explanation': r.explanation or ''
                })

        # Latest Skill Gap Analysis
        latest_gap = SkillGapAnalysis.query.filter_by(user_id=user_id).order_by(SkillGapAnalysis.analyzed_at.desc()).first()
        gap_info = None
        if latest_gap:
            gap_info = {
                'internship_title': latest_gap.internship.title if latest_gap.internship else 'Target Opportunity',
                'company': latest_gap.internship.company if latest_gap.internship else '',
                'coverage_percentage': float(latest_gap.coverage_percentage or 0.0),
                'matched_skills': latest_gap.get_matched_skills(),
                'missing_skills': latest_gap.get_missing_skills()
            }

        # Active Learning Roadmaps
        roadmaps = LearningRoadmap.query.filter_by(user_id=user_id).order_by(LearningRoadmap.created_at.desc()).limit(2).all()
        roadmaps_info = []
        for rm in roadmaps:
            completed_mods = sum(1 for m in rm.modules if m.is_completed or m.status == 'Completed')
            roadmaps_info.append({
                'title': rm.title,
                'target_role': rm.internship.title if rm.internship else (rm.target_role or 'Career Goal'),
                'completion_percentage': float(rm.completion_percentage or 0.0),
                'total_modules': len(rm.modules),
                'completed_modules': completed_mods,
                'remaining_modules': len(rm.modules) - completed_mods
            })

        # Resume info
        has_resume = len(user.resumes) > 0

        return {
            'user_id': user.id,
            'full_name': user.full_name,
            'email': user.email,
            'college': user.college or 'Institution',
            'department': user.department or 'Computer Science',
            'degree': user.degree or 'B.Tech',
            'semester': user.semester or '6th Semester',
            'target_role': target_role,
            'cluster_name': cluster_name,
            'verified_skills': skills_info,
            'verified_skill_names': list(verified_skill_names),
            'has_resume': has_resume,
            'recommendations': recs_info,
            'latest_skill_gap': gap_info,
            'roadmaps': roadmaps_info
        }

    # =========================================================================
    # 2. Intent Classification
    # =========================================================================
    def classify_intent(self, text: str) -> str:
        """Determines the primary conversational intention of the student's query."""
        msg = text.lower().strip()

        # Greetings
        if re.search(r'\b(hello|hi|hey|good\s+morning|good\s+evening|who\s+are\s+you)\b', msg):
            return 'greeting'

        # Interview preparation (check before general internship)
        if any(k in msg for k in [
            'interview', 'mock interview', 'interview question', 'hr question',
            'technical interview', 'behavioral question', 'practice question', 'prepare me'
        ]):
            return 'interview_prep'

        # Resume improvement (check before general internship)
        if any(k in msg for k in [
            'resume', 'cv', 'improve my resume', 'resume review', 'bullet point',
            'resume section', 'portfolio', 'ats', 'resume feedback'
        ]):
            return 'resume_improvement'

        # Skill gap & missing skills
        if any(k in msg for k in [
            'missing', 'skill gap', 'what skills', 'skills to learn', 'what should i learn',
            'deficit', 'need to learn', 'skills am i missing', 'gap analysis', 'learn next'
        ]):
            return 'skill_gap_guidance'

        # Learning Roadmap
        if any(k in msg for k in [
            'roadmap', 'curriculum', 'module', 'learning path', 'how long',
            'study plan', 'prerequisite', 'course', 'progress'
        ]):
            return 'roadmap_guidance'

        # Career path & guidance
        if any(k in msg for k in [
            'career path', 'career options', 'future role', 'career advice',
            'what can i become', 'direction', 'career trajectory'
        ]):
            return 'career_path'

        # Internship guidance & selection
        if any(k in msg for k in [
            'internship', 'recommend', 'which internship', 'best internship', 'suit my profile',
            'matching', 'suitable role', 'internship options', 'openings', 'opportunities'
        ]):
            return 'internship_guidance'

        # Technical programming queries
        if any(k in msg for k in [
            'python', 'sql', 'javascript', 'react', 'docker', 'machine learning', 'ai',
            'algorithm', 'code', 'database', 'rest api', 'pandas', 'numpy', 'scikit'
        ]):
            return 'technical_question'

        return 'general'

    # =========================================================================
    # 3. Context-Grounded Expert Response Generator (Zero-Hallucination Fallback)
    # =========================================================================
    def generate_grounded_response(self, user_id: int, message: str, intent: str) -> Tuple[str, List[str]]:
        """Generates accurate, student-grounded advisory responses."""
        ctx = self.get_student_context(user_id)
        name = ctx['full_name']
        skills = ctx['verified_skill_names']
        skills_str = ", ".join(skills) if skills else "No verified skills recorded yet"
        recs = ctx['recommendations']
        gap = ctx['latest_skill_gap']
        roadmaps = ctx['roadmaps']

        suggestions = []

        if intent == 'greeting':
            reply = (
                f"Hello **{name}**! 👋 I am your **InternAI Career Assistant**.\n\n"
                f"I have direct access to your verified academic competencies ({len(skills)} verified skills), "
                f"internship recommendations, and skill-gap metrics. How can I help you accelerate your career today?"
            )
            suggestions = [
                "Which internship suits my profile?",
                "What skills am I missing?",
                "How can I improve my resume?",
                "Prepare me for an interview"
            ]

        elif intent == 'internship_guidance':
            if recs:
                top_intern = recs[0]
                rec_list_md = "\n".join([
                    f"- **{r['title']}** at *{r['company']}* ({r['match_score']}% Match &bull; {r['domain']})"
                    for r in recs
                ])
                reply = (
                    f"### 🎯 Top Internship Recommendations for {name}\n\n"
                    f"Based on your verified skills in **{skills_str}**, our Machine Learning recommendation engine identified these top opportunities:\n\n"
                    f"{rec_list_md}\n\n"
                    f"**Why {top_intern['title']} is your strongest match:**\n"
                    f"{top_intern['explanation'] or 'It strongly aligns with your verified technical competencies.'}\n\n"
                    f"Would you like me to analyze what skills you are missing for this specific role, or generate a tailored learning roadmap?"
                )
            else:
                reply = (
                    f"I see you don't have any generated internship recommendations yet, {name}.\n\n"
                    f"You currently have **{len(skills)} verified skills** ({skills_str}). "
                    f"Please navigate to the **Recommendations** page to run our TF-IDF matching engine, "
                    f"or upload your resume to index more skills!"
                )
            suggestions = [
                "What skills am I missing for this role?",
                "What should I learn next?",
                "Prepare me for an interview",
                "How can I improve my resume?"
            ]

        elif intent == 'skill_gap_guidance':
            if gap and gap.get('missing_skills'):
                missing_list = gap['missing_skills']
                missing_md = "\n".join([f"- **{s}** (Recommended Priority: High)" for s in missing_list])
                matched_md = ", ".join(gap.get('matched_skills', [])) or "None"

                reply = (
                    f"### 🔍 Skill Gap Breakdown for {gap['internship_title']}\n\n"
                    f"Your current readiness score is **{gap['coverage_percentage']}%**.\n\n"
                    f"**Skills You Already Have:**\n"
                    f"✅ {matched_md}\n\n"
                    f"**Missing Skills to Learn:**\n"
                    f"{missing_md}\n\n"
                    f"**Recommended Learning Sequence:**\n"
                    f"1. Start with core foundation tools ({missing_list[0] if missing_list else 'Git'}).\n"
                    f"2. Move to deployment & framework practical exercises.\n"
                    f"3. Generate an AI Learning Roadmap to track progress week-by-week!"
                )
            elif skills:
                # Suggest common high-yield skills based on their verified skills
                common_complementary = ['Docker', 'Git', 'SQL', 'REST APIs', 'Cloud Computing (AWS)']
                needed = [s for s in common_complementary if s not in skills]
                reply = (
                    f"### 📈 Recommended Skills to Acquire\n\n"
                    f"You already have strong verified foundations in **{skills_str}**.\n\n"
                    f"To maximize your internship eligibility across top tech companies, I recommend acquiring:\n"
                    f"{''.join([f'- **{s}**: Highly demanded across modern engineering teams.\n' for s in needed[:3]])}\n"
                    f"Would you like to build an automated Learning Roadmap for these missing competencies?"
                )
            else:
                reply = (
                    f"You haven't indexed any verified skills yet, {name}. "
                    f"Head over to the **Resume Analyzer** page to parse your PDF resume, "
                    f"or add skills on your **Profile** page so I can provide precise deficit comparisons!"
                )
            suggestions = [
                "Generate a learning roadmap",
                "Which internship suits my profile?",
                "Prepare me for a technical interview",
                "How to improve my resume?"
            ]

        elif intent == 'resume_improvement':
            resume_status = "✅ Parsed in System" if ctx['has_resume'] else "⚠️ No resume uploaded yet"
            reply = (
                f"### 📄 Actionable Resume Improvement Guide\n\n"
                f"**Resume Parsing Status:** {resume_status}\n"
                f"**Candidate Profile:** {name} &bull; {ctx['department']} ({ctx['degree']})\n\n"
                f"**Key Recommendations to Boost Your ATS & Match Score:**\n"
                f"1. **Highlight Your Verified Skills Explicitly:**\n"
                f"   Ensure `{skills_str}` appear in a dedicated 'Technical Skills' section separated by categories.\n\n"
                f"2. **Use the Google X-Y-Z Achievement Formula:**\n"
                f"   Instead of *'Wrote machine learning models in Python'*, write:\n"
                f"   *\"Engineered customer churn classifier using Scikit-Learn and Pandas, achieving 89% ROC-AUC and reducing false alarms by 14%.\"*\n\n"
                f"3. **Showcase Practical Capstone Projects:**\n"
                f"   Include GitHub links with READMEs, architecture diagrams, and deployed links.\n\n"
                f"4. **Truth in Qualifications:**\n"
                f"   Never fabricate experience; employers verify competencies through technical assessments.\n"
            )
            suggestions = [
                "What skills am I missing?",
                "Prepare me for an internship interview",
                "Which internship suits my profile?",
                "What should I learn next?"
            ]

        elif intent == 'roadmap_guidance':
            if roadmaps:
                rm = roadmaps[0]
                reply = (
                    f"### 🗺️ Active Learning Roadmap: {rm['title']}\n\n"
                    f"**Target Role:** {rm['target_role']}\n"
                    f"**Progress:** **{rm['completion_percentage']}%** Completed ({rm['completed_modules']} of {rm['total_modules']} modules finished).\n"
                    f"**Remaining Modules:** {rm['remaining_modules']}\n\n"
                    f"**Recommended Next Step:**\n"
                    f"Log into the **Learning Roadmap** tab to complete your next scheduled practical milestone and mark it complete to update your overall match percentage!"
                )
            else:
                reply = (
                    f"You don't have an active learning roadmap yet, {name}.\n\n"
                    f"Based on your current verified skills ({skills_str}), "
                    f"you can generate an automated topological roadmap on the **Learning Roadmap** page. "
                    f"It will sequence your missing skills with weekly duration estimates and practical projects!"
                )
            suggestions = [
                "What skills am I missing?",
                "Which internship suits my profile?",
                "Prepare me for an interview"
            ]

        elif intent == 'interview_prep':
            # Formulate targeted technical and HR interview questions grounded in student's verified skills
            target_tech = skills[0] if skills else "Python"
            reply = (
                f"### 💼 Technical & Behavioral Interview Prep for {name}\n\n"
                f"Targeted for a **{ctx['target_role']}** position based on your competencies in **{target_tech}**:\n\n"
                f"#### Question 1 (Technical &ndash; Core Concepts):\n"
                f"**\"How do lists and dictionaries differ in Python regarding internal memory implementation and lookup time complexity?\"**\n"
                f"*Expected Answer:* Lists are contiguous dynamic arrays ($O(1)$ by index, $O(n)$ search), whereas dictionaries use hash tables with pseudo-random probing, giving average $O(1)$ amortized lookups.\n\n"
                f"#### Question 2 (Problem Solving & Systems):\n"
                f"**\"How do you detect and handle missing data or outliers in a dataset before feeding it to a model?\"**\n"
                f"*Expected Answer:* Check with `df.isnull().sum()`. Impute with mean/median for numerical data or mode for categorical, or use KNN/iterative imputer. Flag outliers using IQR or Z-score.\n\n"
                f"#### Question 3 (Behavioral / HR):\n"
                f"**\"Tell me about a challenging bug you encountered in a project and how you diagnosed it.\"**\n"
                f"*Tip:* Structure response with the STAR framework (Situation, Task, Action, Result).\n"
            )
            suggestions = [
                "Give me another technical question",
                "What skills am I missing?",
                "How to improve my resume?",
                "Explain my internship recommendations"
            ]

        elif intent == 'career_path':
            reply = (
                f"### 🚀 Career Trajectories for {ctx['department']} Students\n\n"
                f"Given your verified skills in **{skills_str}**, here are 3 high-impact career pathways:\n\n"
                f"1. **Machine Learning / AI Engineer:**\n"
                f"   - *Primary Stack:* Python, Scikit-learn, PyTorch, SQL, Docker, FastAPI.\n"
                f"   - *Focus:* Building predictive models, training pipelines, and embedding AI services into production.\n\n"
                f"2. **Data Science & Analytics Specialist:**\n"
                f"   - *Primary Stack:* Python, Pandas, SQL, Tableau/PowerBI, Statistics, Business Intelligence.\n"
                f"   - *Focus:* Extracting strategic insights, KPI tracking, and statistical hypothesis testing.\n\n"
                f"3. **Full-Stack Python & Cloud Developer:**\n"
                f"   - *Primary Stack:* Python (Flask/Django), React.js, PostgreSQL, Docker, AWS/GCP.\n"
                f"   - *Focus:* End-to-end web applications, microservices, and database modeling.\n\n"
                f"Which of these directions interests you most?"
            )
            suggestions = [
                "Which internship suits my profile?",
                "What skills am I missing for Machine Learning?",
                "Prepare me for an interview"
            ]

        elif intent == 'technical_question':
            reply = (
                f"### 💡 Technical Programming Guidance\n\n"
                f"Regarding your query on technical concepts: I can help explain algorithms, data structures, "
                f"framework conventions, or machine learning pipelines (e.g. TF-IDF vectorization, cosine similarity, "
                f"Flask REST APIs, SQLAlchemy ORM, or database indexing).\n\n"
                f"Feel free to ask a specific question like *'Explain TF-IDF vectorization'* or *'How does SQL indexing work?'*!"
            )
            suggestions = [
                "Explain TF-IDF vectorization",
                "What skills am I missing?",
                "Prepare me for an interview"
            ]

        else: # General fallback
            reply = (
                f"I understand your query, {name}! As your **InternAI Career Assistant**, "
                f"I can provide direct guidance based on your verified skills ({skills_str}), "
                f"your {len(recs)} recommended internships, or help you prepare for technical interviews.\n\n"
                f"You can ask me:\n"
                f"- *'Which internship suits my profile?'*\n"
                f"- *'What skills am I missing?'*\n"
                f"- *'How can I improve my resume?'*\n"
                f"- *'Prepare me for a technical interview.'*"
            )
            suggestions = [
                "Which internship suits my profile?",
                "What skills am I missing?",
                "How to improve my resume?",
                "Prepare me for an interview"
            ]

        return reply, suggestions

    # =========================================================================
    # 4. LLM API Integration (Gemini / OpenAI) with Safe Fallback
    # =========================================================================
    def call_external_llm(self, user_id: int, message: str, conversation_history: List[Dict[str, str]]) -> Optional[str]:
        """Calls external LLM (Gemini or OpenAI) if configured via environment variables."""
        gemini_api_key = os.environ.get('GEMINI_API_KEY')
        openai_api_key = os.environ.get('OPENAI_API_KEY')

        if not gemini_api_key and not openai_api_key:
            return None

        ctx = self.get_student_context(user_id)
        system_prompt = (
            f"You are the InternAI Career Assistant, an intelligent career advisor integrated into a university "
            f"internship and skill gap analysis system. You provide student-friendly, encouraging, and accurate advice.\n"
            f"STUDENT CONTEXT (GROUND TRUTH - NEVER FABRICATE QUALIFICATIONS):\n"
            f"- Name: {ctx['full_name']}\n"
            f"- Degree & Major: {ctx['degree']} in {ctx['department']} ({ctx['college']})\n"
            f"- Current Semester: {ctx['semester']}\n"
            f"- Target Career Goal: {ctx['target_role']} (Cluster: {ctx['cluster_name']})\n"
            f"- Verified Technical Skills: {', '.join(ctx['verified_skill_names']) if ctx['verified_skill_names'] else 'None'}\n"
            f"- Recommendations: {json.dumps(ctx['recommendations'])}\n"
            f"- Skill Gap Status: {json.dumps(ctx['latest_skill_gap'])}\n"
            f"- Learning Roadmaps: {json.dumps(ctx['roadmaps'])}\n"
            f"RULES:\n"
            f"1. Only cite skills the student has as verified if they are in Verified Technical Skills.\n"
            f"2. Reference their actual recommended internships and missing skills.\n"
            f"3. Format responses in clean GitHub-style Markdown with clear headings and bullet points."
        )

        # 1. Try Gemini if configured
        if gemini_api_key:
            try:
                import urllib.request
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={gemini_api_key}"
                contents = [{"role": "user", "parts": [{"text": system_prompt + "\n\nUser Question: " + message}]}]
                payload = json.dumps({"contents": contents}).encode('utf-8')
                req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'}, method='POST')
                with urllib.request.urlopen(req, timeout=5) as resp:
                    res_data = json.loads(resp.read().decode('utf-8'))
                    text = res_data['candidates'][0]['content']['parts'][0]['text']
                    return text
            except Exception as e:
                print(f"[CareerAssistant] Gemini API call bypassed or timed out: {e}")

        # 2. Try OpenAI if configured
        if openai_api_key:
            try:
                import urllib.request
                url = "https://api.openai.com/v1/chat/completions"
                messages = [{"role": "system", "content": system_prompt}]
                for ch in conversation_history[-4:]:
                    messages.append({"role": ch.get('role', 'user'), "content": ch.get('content', '')})
                messages.append({"role": "user", "content": message})
                payload = json.dumps({"model": "gpt-4o-mini", "messages": messages, "temperature": 0.7}).encode('utf-8')
                req = urllib.request.Request(
                    url, data=payload,
                    headers={'Content-Type': 'application/json', 'Authorization': f"Bearer {openai_api_key}"},
                    method='POST'
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    res_data = json.loads(resp.read().decode('utf-8'))
                    return res_data['choices'][0]['message']['content']
            except Exception as e:
                print(f"[CareerAssistant] OpenAI API call bypassed or timed out: {e}")

        return None

    # =========================================================================
    # 5. Core Chat Dispatcher & Conversation Persistence
    # =========================================================================
    def process_student_message(
        self,
        user_id: int,
        message_text: str,
        conversation_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Processes incoming user message, persists to database, and generates assistant response."""
        clean_text = message_text.strip()
        if not clean_text:
            raise ValueError("Message content cannot be empty.")
        if len(clean_text) > 3000:
            raise ValueError("Message exceeds maximum allowed length (3,000 characters).")

        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        # Resolve or create conversation thread
        conv = None
        if conversation_id:
            conv = db.session.get(ChatConversation, conversation_id)
            if not conv or conv.user_id != user_id:
                raise ValueError("Conversation not found or access denied.")
        
        if not conv:
            # Generate sensible title from first message
            conv_title = clean_text[:40] + ("..." if len(clean_text) > 40 else "")
            conv = ChatConversation(user_id=user_id, title=conv_title)
            db.session.add(conv)
            db.session.flush()

        # Save user message
        intent = self.classify_intent(clean_text)
        user_msg = ChatMessage(
            conversation_id=conv.id,
            user_id=user_id,
            role='user',
            content=clean_text,
            intent=intent
        )
        db.session.add(user_msg)
        db.session.flush()

        # Prepare conversation history for LLM
        history = [{'role': m.role, 'content': m.content} for m in conv.messages[-6:]]

        # Attempt external LLM if configured
        llm_reply = self.call_external_llm(user_id, clean_text, history)
        source_tag = 'generative_llm' if llm_reply else 'rule_based_career_engine'

        if llm_reply:
            assistant_reply = llm_reply
            suggestions = [
                "Tell me more about this",
                "What skills am I missing?",
                "Which internship suits my profile?",
                "Prepare me for an interview"
            ]
        else:
            assistant_reply, suggestions = self.generate_grounded_response(user_id, clean_text, intent)

        # Save assistant message
        metadata = {
            'source': source_tag,
            'intent': intent,
            'suggestions': suggestions,
            'timestamp': utc_now().isoformat()
        }
        assistant_msg = ChatMessage(
            conversation_id=conv.id,
            user_id=user_id,
            role='assistant',
            content=assistant_reply,
            intent=intent
        )
        assistant_msg.set_metadata(metadata)
        db.session.add(assistant_msg)

        conv.updated_at = utc_now()
        db.session.commit()

        return {
            'conversation_id': conv.id,
            'conversation_title': conv.title,
            'user_message': user_msg.to_dict(),
            'message': assistant_msg.to_dict(),
            'intent': intent,
            'suggestions': suggestions,
            'source': source_tag
        }

    # =========================================================================
    # 6. Conversation Management CRUD
    # =========================================================================
    def create_conversation(self, user_id: int, title: Optional[str] = None) -> Dict[str, Any]:
        """Explicitly starts a new conversation thread."""
        conv_title = (title or "New Career Consultation").strip()
        conv = ChatConversation(user_id=user_id, title=conv_title)
        db.session.add(conv)
        db.session.commit()
        return conv.to_dict()

    def get_user_conversations(self, user_id: int) -> List[Dict[str, Any]]:
        """Retrieves all conversation threads owned by the student."""
        convs = ChatConversation.query.filter_by(user_id=user_id).order_by(ChatConversation.updated_at.desc()).all()
        return [c.to_dict() for c in convs]

    def get_conversation_messages(self, user_id: int, conversation_id: int) -> Dict[str, Any]:
        """Retrieves conversation thread with full message history for the owner."""
        conv = db.session.get(ChatConversation, conversation_id)
        if not conv or conv.user_id != user_id:
            raise ValueError(f"Conversation #{conversation_id} not found or access denied.")
        return conv.to_dict(include_messages=True)

    def delete_conversation(self, user_id: int, conversation_id: int) -> bool:
        """Deletes a conversation thread and cascades its messages."""
        conv = db.session.get(ChatConversation, conversation_id)
        if not conv or conv.user_id != user_id:
            raise ValueError(f"Conversation #{conversation_id} not found or access denied.")
        db.session.delete(conv)
        db.session.commit()
        return True
