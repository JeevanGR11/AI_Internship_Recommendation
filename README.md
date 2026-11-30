# InternAI 🎓🤖
## AI-Based Internship Recommendation and Skill Gap Analysis System Using Machine Learning

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Flask Version](https://img.shields.io/badge/Flask-3.0.3-green.svg)](https://palletsprojects.com/p/flask/)
[![Database](https://img.shields.io/badge/MySQL-8.0-orange.svg)](https://www.mysql.com/)
[![Machine Learning](https://img.shields.io/badge/Scikit--Learn-1.4.2-yellow.svg)](https://scikit-learn.org/)
[![Tests Status](https://img.shields.io/badge/Tests-141%20Passed%20(100%25)-brightgreen.svg)]()
[![License](https://img.shields.io/badge/License-MIT-purple.svg)]()

InternAI is an enterprise-grade academic and career intelligence platform designed to bridge the gap between undergraduate computer science students and the internship market. By combining **Natural Language Processing (NLP)** resume extraction, **Scikit-Learn TF-IDF vectorization**, **Cosine Similarity ranking**, **diagnostic skill gap analysis**, and **personalized learning roadmap generation**, InternAI empowers students with transparent matching and actionable upskilling roadmaps.

---

## 📑 Table of Contents
1. [Problem Statement & Objectives](#-problem-statement--objectives)
2. [Key System Features](#-key-system-features)
3. [Technology Stack](#-technology-stack)
4. [System Architecture](#-system-architecture)
5. [Machine Learning Methodology & Validation](#-machine-learning-methodology--validation)
6. [Project Directory Structure](#-project-directory-structure)
7. [Database Setup & Configuration](#-database-setup--configuration)
8. [Installation & Local Startup](#-installation--local-startup)
9. [REST API Documentation](#-rest-api-documentation)
10. [Automated Testing & Regression](#-automated-testing--regression)
11. [Production Deployment Guide](#-production-deployment-guide)
12. [Security & Compliance](#-security--compliance)
13. [Limitations & Future Scope](#-limitations--future-scope)

---

## 🎯 Problem Statement & Objectives

### The Problem
Traditional job portals suffer from keyword-blind search, noisy listing feeds, and lack of diagnostic feedback. Students submitting resumes rarely understand *why* they were disqualified or *what specific technical competencies* they need to acquire to land their desired roles.

### Objectives
1. **Automated Resume Ingestion**: Extract technical skill entities from raw PDF resumes using text mining and semantic taxonomy lookup.
2. **Intelligent Match Scoring**: Generate ranked internship recommendations using TF-IDF vectorization and multi-criteria weighted scoring.
3. **Diagnostic Skill Gap Analysis**: Categorize student competencies against industry postings into matched mandatory, matched preferred, missing critical, and prioritized gaps.
4. **Actionable Roadmap Generation**: Automatically structure 4–8 week learning milestones with curated technical resources to eliminate identified deficiencies.
5. **Full Application Tracking & Alerts**: Provide student lifecycle tracking from shortlist to offer, backed by automated deadline and interview reminders.

---

## 🌟 Key System Features

- **Personalized Student Dashboard**: Clean light-theme interface with verified skills count, top match percentage, learning progress, application metrics, and active notifications.
- **NLP Resume Analyzer**: Drag-and-drop PDF extraction with magic byte header validation, section isolation, and automatic profile taxonomy synchronization.
- **Transparent Recommendation Engine**: Explainable recommendations detailing exact mathematical breakdowns and matched/missing competencies.
- **Skill Gap Diagnostics**: Visual readiness percentage, radar comparison charts, and weighted priority queues for missing capabilities.
- **AI Career Assistant Chatbot**: Context-grounded multi-turn conversational agent answering queries on resumes, roadmaps, and career strategies without hallucination.
- **Internship Application Tracker**: KanBan-style lifecycle pipeline (`Saved`, `Applied`, `Assessment`, `Interview Scheduled`, `Interview Completed`, `Selected`, `Rejected`).
- **In-App Notification Center**: Real-time top-bar dropdown alerts with background scheduler checking deadlines (7d, 3d, 1d) and interview countdowns (24h, 1h).
- **Admin Control Center**: System telemetry, internship posting management, student account controls, skills catalog editing, and emergency announcements broadcast.
- **PDF & CSV Exporting**: Generate official printable diagnostic evaluation reports, learning roadmaps, and tabular data exports.

---

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript (ES6+ Vanilla & Fetch API), Bootstrap 5.3, Chart.js 4.4, Bootstrap Icons |
| **Backend** | Python 3.10+, Flask 3.0.3, Flask-SQLAlchemy 3.1, Flask-CORS, Werkzeug Security, Gunicorn WSGI |
| **Machine Learning** | Scikit-learn 1.4.2 (TfidfVectorizer, Cosine Similarity, K-Means), Pandas 2.2, NumPy 1.26 |
| **NLP & Text Mining** | `pdfplumber` 0.11, NLTK 3.8.1, Canonical Skill Taxonomy (300+ Tech Skills) |
| **Database** | MySQL 8.0 (Production with InnoDB & Foreign Key Cascades) / SQLite (Resilient Dev Fallback) |
| **PDF Reporting** | ReportLab 4.0 (Enterprise Canvas PDF Generation) |
| **Task Scheduling** | Python Daemon Thread Scheduler with Werkzeug Reloader Guard |

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph Client ["Frontend User Interface"]
        UI_Student["Student Portal (Dashboard, Resume, Recommendations, Roadmap)"]
        UI_Admin["Admin Management Console"]
        UI_Navbar["Top Navbar Bell Dropdown & Global Notifications"]
    end

    subgraph Server ["Flask Application Backend"]
        AuthRoute["Auth & Session Controller"]
        ProfileRoute["Profile & Resume Controller"]
        MLRoute["ML Recommendation Controller"]
        GapRoute["Skill Gap & Roadmap Controller"]
        ChatRoute["AI Career Assistant (NLP)"]
        AppRoute["Application Tracker Controller"]
        NotifRoute["Notification & Email Controller"]
        AdminRoute["Admin Platform Controller"]
    end

    subgraph ML_Engines ["Machine Learning Subsystem"]
        Parser["PDF Text Parser (pdfplumber)"]
        Extractor["NLP Skill Taxonomy Extractor"]
        TFIDF["TF-IDF Vectorizer (Scikit-Learn)"]
        Cosine["Cosine Similarity Matrix"]
        Scorer["Multi-Criteria Scoring Engine"]
        RoadmapGen["Milestone Roadmap Generator"]
    end

    subgraph Storage ["Data Persistence"]
        DB[(MySQL 8.0 / SQLite)]
        PDF_Store["Secure Uploads Storage (/backend/uploads)"]
    end

    UI_Student -->|REST / JSON| Server
    UI_Admin -->|REST / JSON| Server
    UI_Navbar -->|Polling / Events| NotifRoute

    ProfileRoute --> Parser --> Extractor
    MLRoute --> TFIDF --> Cosine --> Scorer
    GapRoute --> RoadmapGen
    Server --> DB
    Server --> PDF_Store
```

---

## 📊 Machine Learning Methodology & Validation

### Hybrid Recommendation Formulation
Internship compatibility scores ($S_{final} \in [0, 100\%]$) are calculated using a transparent weighted linear combination:

$$S_{final} = 0.40 \cdot C_{skills} + 0.30 \cdot S_{tfidf} + 0.20 \cdot A_{domain} + 0.10 \cdot E_{edu}$$

Where:
- $C_{skills}$: Exact Technical Skill Overlap Ratio ($\frac{|\text{Student Skills} \cap \text{Required Skills}|}{|\text{Required Skills}|} \times 100$)
- $S_{tfidf}$: Cosine Similarity computed across TF-IDF sparse document vectors of student background and internship job descriptions:
  $$\text{Cosine}(\mathbf{u}, \mathbf{v}) = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\|_2 \|\mathbf{v}\|_2} \times 100$$
- $A_{domain}$: Semantic alignment between student preferred domain and internship field (100% exact, 50% adjacent, 10% cross-field).
- $E_{edu}$: Academic department and qualification compatibility.

### Empirical Benchmark Evaluation Results
Evaluated on curated benchmark test profiles against standard ground truth relevant internship opportunities (`dataset/internships.csv`):

| Evaluation Metric | Benchmark Score | Interpretation |
|---|---|---|
| **Mean Reciprocal Rank (MRR)** | **1.0000** | Top recommendation is ground-truth relevant in 100% of tested profiles |
| **Precision@1** | **1.0000 (100.0%)** | Ranked #1 opportunity is always domain-relevant |
| **Precision@3** | **0.7333 (73.3%)** | Over 7 out of 10 top-3 recommendations are strictly relevant |
| **Recall@3** | **0.9333 (93.3%)** | 93.3% of relevant domain internships appear in student's top-3 feed |
| **Recall@5** | **1.0000 (100.0%)** | 100% of target opportunities appear within student's top-5 feed |
| **F1-Score@3** | **0.8213** | Outstanding balance between precision and retrieval completeness |

*Run reproduction:*
```bash
python backend/ml/evaluate_ml_model.py
```

---

## 📂 Project Directory Structure

```
InternAI/
├── backend/
│   ├── app.py                      # Flask Application Factory & static page routes
│   ├── config.py                   # Multi-environment configuration (Dev/Testing/Prod)
│   ├── wsgi.py                     # Production WSGI entry point (Gunicorn)
│   ├── scheduler.py                # Daemon background scheduler (Deadlines & Interviews)
│   ├── init_db.py                  # Database initialization & seeding script
│   ├── requirements.txt            # Python dependencies
│   ├── ml/                         # Machine Learning subsystem
│   │   ├── evaluate_ml_model.py    # Benchmark evaluation & Information Retrieval tests
│   │   ├── tfidf_vectorizer.py     # Scikit-Learn TF-IDF vectorization
│   │   ├── similarity_engine.py    # Cosine similarity matrix computer
│   │   ├── scoring_engine.py       # Multi-criteria weighted ranking
│   │   ├── skill_extractor.py      # NLP skill dictionary extractor
│   │   ├── skill_gap_analyzer.py   # Diagnostic gap evaluator
│   │   ├── learning_roadmap.py     # Milestone roadmap generator
│   │   ├── resume_parser.py        # PDF text extractor (pdfplumber)
│   │   └── skills_dictionary.py    # Canonical skill taxonomy
│   ├── models/                     # SQLAlchemy 2.0 ORM models (21 tables)
│   ├── routes/                     # Blueprint REST API endpoints (14 modules)
│   ├── services/                   # Business logic layer
│   └── uploads/                    # Local storage for uploaded PDF resumes
├── database/
│   ├── schema.sql                  # Master MySQL 8.0 DDL definitions & seed data
│   ├── backup_restore.md           # Database backup & restore procedures
│   └── internai.db                 # Resilient fallback SQLite database
├── dataset/
│   ├── internships.csv             # Curated benchmark internship listings
│   ├── skills.csv                  # Standard skill categories catalog
│   └── ml_evaluation_results.json  # Quantitative benchmark evaluation report
├── frontend/
│   ├── css/style.css               # Shared design system (Royal-blue palette)
│   ├── js/                         # Modular frontend controllers
│   │   ├── header-notifications.js # Universal navbar notifications bell & mobile sidebar
│   │   ├── dashboard.js            # Student dashboard controller & metrics
│   │   ├── admin.js                # Admin management controller
│   │   ├── skill-gap.js            # Skill gap diagnostic controller
│   │   ├── roadmap.js              # Learning roadmap controller
│   │   └── career-assistant.js     # Chatbot conversational controller
│   ├── dashboard.html              # Main student dashboard
│   ├── profile.html                # Student profile & verified skills
│   ├── resume-analyzer.html        # PDF resume upload & parsing
│   ├── recommendations.html        # ML recommendation feed
│   ├── skill-gap.html              # Diagnostic skill gap analysis
│   ├── roadmap.html                # Personalized learning roadmap
│   ├── career-assistant.html       # AI Career Assistant
│   ├── applications.html           # Application tracking pipeline
│   ├── notifications.html          # Notification center
│   ├── internships.html            # Browse internships directory
│   ├── progress.html               # Technical progress tracking
│   ├── analytics.html              # Visual charts and reporting
│   ├── admin.html                  # Admin portal
│   ├── login.html                  # Login portal
│   └── register.html               # Registration portal
├── .env.example                    # Environment variable configuration template
├── .gitignore                      # Git exclusion rules
├── requirements.txt                # Root Python dependencies
└── README.md                       # Master project documentation
```

---

## 🗄️ Database Setup & Configuration

### Prerequisites
- MySQL 8.0+ running on `localhost:3306` (or use built-in SQLite automatic fallback).

### Database Creation
```bash
# Log into MySQL
mysql -u root -p

# Create Database and import schema
mysql -u root -p < database/schema.sql
```

### Seeding Seed Records
```bash
python backend/init_db.py
```

---

## 🚀 Installation & Local Startup

### 1. Clone & Set Up Environment
```bash
# Clone the repository
git clone https://github.com/your-username/InternAI.git
cd InternAI

# Create Python Virtual Environment
python -m venv venv

# Activate Virtual Environment
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install Dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables
```bash
# Copy template
cp .env.example .env

# Edit .env with your credentials (or leave defaults for offline SQLite mode)
```

### 3. Launch the Application
```bash
python backend/app.py
```
Open **[http://127.0.0.1:5000](http://127.0.0.1:5000)** in your browser.

### 4. Default Seed Accounts
| Role | Email | Password | Access Level |
|---|---|---|---|
| **Student** | `student@internai.local` | `StudentPass123!` | Full Student Portal |
| **Admin** | `admin@internai.local` | `AdminPass123!` | Administrative Control Center |

---

## 📡 REST API Documentation

| Blueprint | Method | Endpoint | Description | Auth Required |
|---|---|---|---|---|
| **Auth** | `POST` | `/api/auth/register` | Register new student account | Public |
| **Auth** | `POST` | `/api/auth/login` | Authenticate student or admin session | Public |
| **Auth** | `POST` | `/api/auth/logout` | Terminate session | Authenticated |
| **Auth** | `GET` | `/api/auth/me` | Fetch active session user details | Authenticated |
| **Profile** | `GET` | `/api/profile` | Retrieve student profile & verified skills | Student |
| **Profile** | `PUT` | `/api/profile` | Update profile information | Student |
| **Profile** | `POST` | `/api/profile/skills` | Add verified technical skill | Student |
| **Resume** | `POST` | `/api/resume/upload` | Multipart upload PDF resume & parse | Student |
| **Recommendations**| `POST` | `/api/recommendations/generate` | Run ML TF-IDF recommendation pipeline | Student |
| **Recommendations**| `GET` | `/api/recommendations` | Retrieve ranked opportunities | Student |
| **Recommendations**| `GET` | `/api/recommendations/<id>/explanation` | Mathematical explanation breakdown | Student |
| **Skill Gap** | `POST` | `/api/skill-gap/analyze` | Evaluate gap against internship ID | Student |
| **Roadmap** | `POST` | `/api/roadmap/generate` | Generate milestone learning roadmap | Student |
| **Roadmap** | `PATCH`| `/api/roadmap/items/<id>/status` | Update module completion status | Student |
| **Chat** | `POST` | `/api/chat/message` | Dispatch message to AI Career Assistant | Student |
| **Applications** | `GET` | `/api/applications` | List tracked student applications | Student |
| **Applications** | `POST`| `/api/applications` | Save or track an internship application | Student |
| **Applications** | `PUT` | `/api/applications/<id>` | Update application status / interview notes| Student |
| **Notifications** | `GET` | `/api/notifications/unread-count`| Poll unread notifications count | Student |
| **Notifications** | `PATCH`| `/api/notifications/read-all` | Mark all alerts as read | Student |
| **Admin** | `GET` | `/api/admin/dashboard/stats` | Retrieve platform-wide telemetry stats | Admin Only |
| **Admin** | `POST`| `/api/admin/announcements` | Publish broadcast announcement | Admin Only |
| **System** | `GET` | `/api/health` | Comprehensive server & DB health check | Public |

---

## 🧪 Automated Testing & Regression

InternAI includes a test suite with **141 automated unit, service, and integration tests**:

```bash
# Run complete test suite across all 15 phases
python -m unittest discover -s backend -p "test_*.py"
```

### Verified Test Breakdown
- `test_auth.py`: Session cookies, password hashing, role enforcement.
- `test_database.py`: Table schema constraints, foreign-key cascades, duplicate protection.
- `test_nlp_engine.py`: PDF parsing, entity extraction, taxonomy normalization.
- `test_recommendations.py`: TF-IDF scoring, Cosine similarity, explanation accuracy.
- `test_skill_gap.py`: Gap classification, readiness scores, priority ranking.
- `test_roadmap.py`: Structured milestone generation and completion tracking.
- `test_admin.py`: Administrative dashboard metrics, authorization guards.
- `test_analytics_reports.py`: Aggregation endpoints, Chart.js datasets, PDF generation.
- `test_chat_assistant.py`: Intent classifier, grounded retrieval, multi-tenant isolation.
- `test_applications.py`: Application tracker pipeline and interview scheduling.
- `test_notifications.py`: Idempotent deduplication ledger, 7d/3d/1d reminders, SMTP fallback.
- `test_system_integration.py`: End-to-end multi-module integration workflow.

**Result: `141/141 passed in 23.7s (0 failures, 0 errors).`**

---

## 🚢 Production Deployment Guide

### A. Backend Deployment (Linux / Gunicorn / Nginx)
1. Install system dependencies:
```bash
sudo apt update && sudo apt install -y python3-pip python3-venv nginx mysql-server
```
2. Run using Gunicorn:
```bash
gunicorn --workers 4 --bind 127.0.0.1:5000 wsgi:app
```
3. Configure Nginx reverse proxy to forward traffic to `127.0.0.1:5000`.

### B. Cloud Hosting (Render / Railway / AWS / Heroku)
- **Build Command**: `pip install -r requirements.txt`
- **Start Command**: `gunicorn wsgi:app`
- **Environment Variables**: Configure `FLASK_ENV=production`, `SECRET_KEY`, and `DATABASE_URL`.

---

## 🔒 Security & Compliance

- **Password Hashing**: Salted PBKDF2 with SHA-256 via Werkzeug Security.
- **Session Protection**: HTTPOnly cookies with `SameSite=Lax` and configurable SSL `Secure` flag.
- **Role-Based Access Control (RBAC)**: Custom decorators (`@login_required`, `@admin_required`) enforcing data ownership.
- **SQL Injection Defense**: 100% parameterized queries via SQLAlchemy ORM.
- **File Upload Safeguards**: MIME validation, PDF magic header (`%PDF-`) verification, UUID renaming, and 16MB file limits.

---

## 🔮 Limitations & Future Scope

### Current Limitations
1. Content-based filtering relies on text overlap and cannot yet capture implicit collaborative preference patterns from historical user clickstreams.
2. Cold-start profiles without any entered or extracted skills depend solely on academic major and career preference.

### Future Enhancements
1. **Transformer Embeddings**: Integrate Sentence-Transformers (`all-MiniLM-L6-v2`) for deep dense semantic representations of resumes and job descriptions.
2. **Collaborative Filtering**: Implement Matrix Factorization (LightFM) as student application logs accumulate.
3. **Automated Web Scraping**: Ingest real-time verified internships from corporate career APIs.
4. **Mobile Native Application**: Package frontend using Capacitor or React Native.
