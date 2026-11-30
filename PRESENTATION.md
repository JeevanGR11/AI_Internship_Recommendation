# InternAI: AI-Based Internship Recommendation and Skill Gap Analysis System

## Major Project Presentation Slide Deck

---

### Slide 1: Title Slide
- **Project Title**: InternAI – AI-Based Internship Recommendation and Skill Gap Analysis System Using Machine Learning
- **Domain**: Machine Learning, Natural Language Processing, Web Engineering
- **Technologies**: Python Flask, Scikit-Learn, MySQL 8.0, Chart.js, Bootstrap 5
- **Presenter**: Project Team
- **Degree**: Bachelor of Technology in Computer Science & Engineering

---

### Slide 2: Problem Statement
- **The Challenge**:
  - Over 1.5 million engineering graduates enter the market annually in search of internships.
  - Traditional portals (LinkedIn, Internshala) rely on rigid keyword searches with zero transparency.
  - Rejection emails are generic: students receive no diagnostic feedback on *why* they failed.
  - No actionable bridge between identifying a dream internship and acquiring the missing qualifications.
- **Our Goal**: Transform job portals from passive directories into diagnostic, AI-driven career accelerators.

---

### Slide 3: Proposed Solution - InternAI
- An integrated platform delivering:
  1. **Automated Resume Parsing**: Ingests PDF resumes and extracts technical skills via NLP.
  2. **Intelligent Match Scoring**: Ranks internships using TF-IDF vectorization and Cosine Similarity.
  3. **Diagnostic Skill Gap Analysis**: Quantifies exact readiness percentage and missing required skills.
  4. **Personalized Learning Roadmaps**: Automatically structures 4–8 week learning milestones with curated resources.
  5. **Context-Grounded AI Career Assistant**: Chatbot providing resume tips and interview advice.
  6. **Application Tracking & Alerts**: Tracks application statuses with proactive deadline and interview countdowns.

---

### Slide 4: System Architecture
- **Three-Tier MVC Architecture**:
  - **Client Tier**: Responsive HTML5, Vanilla JavaScript (ES6+), Bootstrap 5, Chart.js.
  - **Application Tier**: Python Flask with 14 modular REST Blueprints.
  - **Machine Learning Subsystem**: Scikit-Learn TF-IDF, Cosine Similarity, Skill Gap Diagnostic Engine.
  - **Data Tier**: MySQL 8.0 (20 normalized tables) with SQLite automatic offline fallback.

---

### Slide 5: Natural Language Processing (NLP) Pipeline
- **PDF Resume Ingestion**:
  - Header byte validation (`%PDF-`) to reject corrupt files.
  - Multi-column layout text extraction using `pdfplumber`.
  - Tokenization, punctuation stripping, and lowercasing.
  - Canonical taxonomy lookup across 300+ technical skills.
  - Normalization of aliases (`react` $\to$ `React.js`, `sklearn` $\to$ `Scikit-Learn`, `k8s` $\to$ `Kubernetes`).

---

### Slide 6: Recommendation Algorithm & Mathematics
- **Multi-Criteria Weighted Linear Formulation**:
  $$\text{Final Score} = (0.40 \cdot C_{\text{skills}}) + (0.30 \cdot S_{\text{tfidf}}) + (0.20 \cdot A_{\text{domain}}) + (0.10 \cdot E_{\text{edu}})$$
- **Components**:
  - **Skill Overlap Ratio ($C_{\text{skills}}$)**: Percentage of required skills possessed.
  - **TF-IDF Semantic Similarity ($S_{\text{tfidf}}$)**:
    $$\text{Cosine}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2} \times 100$$
  - **Domain Alignment ($A_{\text{domain}}$)**: Compatibility between student career interest and internship domain.
  - **Education Level ($E_{\text{edu}}$)**: Academic eligibility.

---

### Slide 7: Diagnostic Skill Gap Analysis
- When a student inspects any target internship:
  - **Readiness Score (%)**: Ratio of matched mandatory competencies.
  - **Categorized Gap Breakdown**:
    - *Matched Mandatory Skills* (e.g., Python, SQL)
    - *Missing Mandatory Skills* (e.g., PyTorch)
    - *Matched & Missing Preferred Skills* (e.g., Docker)
  - **Priority Queue**: Ranks missing skills based on real-time market frequency across all postings.

---

### Slide 8: Automated Learning Roadmap Generator
- Converts missing competencies into structured curricula:
  - **Duration**: Dynamically scoped (4, 6, or 8 weeks) based on total missing skills.
  - **Weekly Modules**: Clear topic objectives, theoretical explanations, and practical coding exercises.
  - **Curated Technical Documentation**: Direct links to official documentation (Python Docs, React Dev, etc.).
  - **Interactive Checklists**: Students check off completed modules to update their live completion progress.

---

### Slide 9: AI Career Assistant & Application Tracker
- **AI Career Assistant**:
  - Intent classification across 6 career intents.
  - Context-grounded retrieval: queries student's actual database profile (zero hallucination).
  - Multi-turn conversation persistence in database.
- **Application Tracker**:
  - Full pipeline: `Saved` $\to$ `Applied` $\to$ `Assessment` $\to$ `Interview Scheduled` $\to$ `Selected`.
  - Proactive background notifications: 7-day, 3-day, and 1-day deadline reminders, plus 24h/1h interview alerts.

---

### Slide 10: Admin Management Portal
- Institutional administrator controls:
  - System telemetry: total students, active internships, roadmaps generated, application activity.
  - Live activity audit log stream.
  - Internship posting, editing, and expiration toggling.
  - Skills taxonomy management.
  - Platform-wide emergency broadcast announcements with priority tags.

---

### Slide 11: Database Design
- **20 Normalized Tables in MySQL 8.0**:
  - Core: `users`, `student_profiles`, `skills`, `student_skills`.
  - Internships: `internships`, `internship_skills`.
  - ML & Analytics: `resume_records`, `recommendations`, `skill_gap_analysis`.
  - Roadmaps: `learning_roadmaps`, `roadmap_modules`, `roadmap_resources`.
  - Chat & Tracking: `chat_conversations`, `chat_messages`, `internship_applications`.
  - Notifications: `notifications`, `notification_events`, `announcements`, `email_delivery_logs`.

---

### Slide 12: Machine Learning Benchmark Evaluation
- **Quantitative Results on Standard Ground-Truth Test Profiles**:
  - **Mean Reciprocal Rank (MRR)**: **1.0000** (Top-ranked match is ground-truth relevant in 100% of cases)
  - **Precision@1**: **1.0000 (100.0%)**
  - **Precision@3**: **0.7333 (73.3%)**
  - **Recall@3**: **0.9333 (93.3%)**
  - **Recall@5**: **1.0000 (100.0%)**
  - **F1-Score@3**: **0.8213**

---

### Slide 13: Software Verification & Test Suite
- **Comprehensive Automated Regression**:
  - Executed across all 15 project phases.
  - **Total Tests**: **141 Tests**
  - **Failures**: **0**
  - **Errors**: **0**
  - **Pass Rate**: **100%**
  - **Execution Time**: **23.7 seconds**

---

### Slide 14: Demonstration Workflow
1. Student Registration & Profile Setup.
2. PDF Resume Upload & NLP Skill Extraction.
3. ML Recommendation Generation & Explanation Breakdown.
4. Skill Gap Diagnostic Audit.
5. Personalized Learning Roadmap Generation & Progress Checkoff.
6. AI Career Assistant Conversation.
7. Application Tracking & Interview Scheduling.
8. Background Notification Delivery.
9. Admin Control Center & System Broadcasts.

---

### Slide 15: Conclusion & Future Scope
- **Conclusion**: InternAI successfully delivers a robust, mathematically grounded, transparent career development platform that bridges the gap between students and the tech industry.
- **Future Enhancements**:
  - Transformer dense embeddings (Sentence-BERT).
  - Collaborative filtering matrix factorization (LightFM).
  - Direct integration with university placement cell APIs.
  - Mobile native packaging via Capacitor/React Native.
