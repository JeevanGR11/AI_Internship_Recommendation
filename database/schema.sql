-- =============================================================================
-- InternAI - Master Production Database Schema (MySQL 8.0)
-- AI-Based Internship Recommendation and Skill Gap Analysis System Using ML
-- Complete Schema covering Phases 1 through 15
-- =============================================================================

CREATE DATABASE IF NOT EXISTS internai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE internai_db;

-- -----------------------------------------------------------------------------
-- 1. Users Table (Core Authentication & Role Management)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    mobile VARCHAR(20),
    college VARCHAR(150),
    degree VARCHAR(100),
    department VARCHAR(100),
    semester VARCHAR(20),
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('student', 'admin') DEFAULT 'student',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_email (email),
    INDEX idx_user_role (role)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 2. Student Profiles Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS student_profiles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    university VARCHAR(150),
    major VARCHAR(100),
    graduation_year INT,
    gpa DECIMAL(3, 2),
    career_interest VARCHAR(120),
    preferred_domain VARCHAR(120),
    experience_level VARCHAR(50) DEFAULT 'Student / Fresher',
    github_url VARCHAR(255),
    linkedin_url VARCHAR(255),
    portfolio_url VARCHAR(255),
    bio TEXT,
    target_role VARCHAR(100),
    cluster_id INT DEFAULT -1,
    cluster_name VARCHAR(100) DEFAULT 'Unclustered',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 3. Skills Taxonomy Catalog
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    category VARCHAR(80) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_skill_name (name),
    INDEX idx_skill_category (category)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 4. Student Skills (Verified Technical Skills Many-to-Many)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS student_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    skill_id INT NOT NULL,
    proficiency ENUM('beginner', 'intermediate', 'advanced') DEFAULT 'intermediate',
    source ENUM('resume_extracted', 'manual', 'completed_roadmap') DEFAULT 'manual',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_skill (user_id, skill_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 5. Internships Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS internships (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(150) NOT NULL,
    company VARCHAR(150) NOT NULL,
    location VARCHAR(100) NOT NULL,
    domain VARCHAR(100) DEFAULT 'Software Development' NOT NULL,
    internship_type VARCHAR(30) DEFAULT 'Remote',
    stipend VARCHAR(60),
    duration VARCHAR(60),
    application_deadline DATETIME,
    application_url VARCHAR(255),
    eligibility_criteria TEXT,
    education_requirements VARCHAR(150),
    description TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_internship_title (title),
    INDEX idx_internship_domain (domain),
    INDEX idx_internship_active (is_active)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 6. Internship Skills (Required & Preferred Skills Association)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS internship_skills (
    id INT AUTO_INCREMENT PRIMARY KEY,
    internship_id INT NOT NULL,
    skill_id INT NOT NULL,
    is_mandatory BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_internship_skill (internship_id, skill_id),
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 7. Resume Records (NLP Resume Analysis Metadata)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS resume_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    extracted_text MEDIUMTEXT,
    extracted_skills_json JSON,
    total_skills_extracted INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 8. Recommendations Table (ML TF-IDF & Cosine Ranked Opportunities)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    internship_id INT NOT NULL,
    match_score DECIMAL(5, 2) NOT NULL,
    similarity_score DECIMAL(5, 4) DEFAULT 0.0,
    matched_skills_json JSON,
    missing_skills_json JSON,
    explanation TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_recommendation (user_id, internship_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE CASCADE,
    INDEX idx_rec_score (match_score)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 9. Skill Gap Analysis Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS skill_gap_analysis (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    internship_id INT NOT NULL,
    coverage_percentage DECIMAL(5, 2) NOT NULL,
    existing_skills_json JSON,
    missing_skills_json JSON,
    missing_required_json JSON,
    analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 10. Learning Roadmaps Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS learning_roadmaps (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    internship_id INT,
    title VARCHAR(200) NOT NULL,
    target_role VARCHAR(150),
    duration_weeks INT DEFAULT 4,
    estimated_total_hours INT DEFAULT 40,
    completion_percentage DECIMAL(5, 2) DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 11. Roadmap Modules Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roadmap_modules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    roadmap_id INT NOT NULL,
    skill_id INT,
    module_order INT DEFAULT 1,
    topic_name VARCHAR(150) NOT NULL,
    skill_name VARCHAR(100) NOT NULL,
    description TEXT,
    learning_objectives_json TEXT,
    prerequisites VARCHAR(255),
    priority VARCHAR(20) DEFAULT 'High',
    estimated_duration_hours INT DEFAULT 10,
    practical_exercise TEXT,
    status VARCHAR(20) DEFAULT 'Pending',
    completed_at DATETIME,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (roadmap_id) REFERENCES learning_roadmaps(id) ON DELETE CASCADE,
    FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 12. Roadmap Resources Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roadmap_resources (
    id INT AUTO_INCREMENT PRIMARY KEY,
    module_id INT NOT NULL,
    resource_type VARCHAR(30) DEFAULT 'Documentation',
    title VARCHAR(200) NOT NULL,
    url VARCHAR(500) NOT NULL,
    estimated_time_minutes INT DEFAULT 30,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (module_id) REFERENCES roadmap_modules(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 13. Chat Conversations Table (Multi-tenant AI Assistant Threads)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_conversations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(200) DEFAULT 'New Career Consultation',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 14. Chat Messages Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chat_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    conversation_id INT NOT NULL,
    sender ENUM('user', 'assistant') NOT NULL,
    content TEXT NOT NULL,
    intent VARCHAR(50),
    suggestions_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES chat_conversations(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 15. Internship Applications Tracker Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS internship_applications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    internship_id INT NOT NULL,
    status ENUM('Saved', 'Applied', 'Assessment', 'Interview Scheduled', 'Interview Completed', 'Selected', 'Rejected', 'Withdrawn') DEFAULT 'Saved',
    applied_date DATETIME,
    interview_date DATETIME,
    interview_round VARCHAR(100),
    interview_mode VARCHAR(50),
    interview_notes TEXT,
    notes TEXT,
    follow_up_date DATETIME,
    feedback TEXT,
    timeline_history JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_internship_app (user_id, internship_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (internship_id) REFERENCES internships(id) ON DELETE CASCADE,
    INDEX idx_app_status (status)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 16. In-App Notifications Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    notification_type VARCHAR(50) NOT NULL,
    related_record_id INT,
    related_type VARCHAR(50),
    is_read BOOLEAN DEFAULT FALSE,
    read_at DATETIME,
    action_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_notif_user_read (user_id, is_read)
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 17. Notification Events (Idempotency Deduplication Ledger)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notification_events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    event_key VARCHAR(150) NOT NULL,
    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_event_key (user_id, event_key),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 18. Announcements Table (Administrative System Broadcasts)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS announcements (
    id INT AUTO_INCREMENT PRIMARY KEY,
    admin_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    content TEXT NOT NULL,
    priority VARCHAR(20) DEFAULT 'Normal',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (admin_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 19. Email Delivery Logs Table (Audit Trail)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS email_delivery_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    recipient_email VARCHAR(150) NOT NULL,
    subject VARCHAR(200) NOT NULL,
    notification_type VARCHAR(50),
    status VARCHAR(30) DEFAULT 'Sent',
    error_message TEXT,
    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- -----------------------------------------------------------------------------
-- 20. Notification Preferences Table
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notification_preferences (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    in_app_enabled BOOLEAN DEFAULT TRUE,
    email_enabled BOOLEAN DEFAULT TRUE,
    interview_reminders BOOLEAN DEFAULT TRUE,
    deadline_reminders BOOLEAN DEFAULT TRUE,
    recommendation_alerts BOOLEAN DEFAULT TRUE,
    status_change_alerts BOOLEAN DEFAULT TRUE,
    roadmap_reminders BOOLEAN DEFAULT TRUE,
    announcement_alerts BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- =============================================================================
-- Initial Data Seeding (Skills & Sample Internships)
-- =============================================================================

INSERT IGNORE INTO skills (id, name, category) VALUES
(1, 'Python', 'Programming Languages'),
(2, 'JavaScript', 'Programming Languages'),
(3, 'TypeScript', 'Programming Languages'),
(4, 'Java', 'Programming Languages'),
(5, 'C++', 'Programming Languages'),
(6, 'SQL', 'Databases'),
(7, 'MySQL', 'Databases'),
(8, 'PostgreSQL', 'Databases'),
(9, 'MongoDB', 'Databases'),
(10, 'HTML5', 'Web Development'),
(11, 'CSS3', 'Web Development'),
(12, 'React.js', 'Frontend Frameworks'),
(13, 'Bootstrap', 'Frontend Frameworks'),
(14, 'Node.js', 'Backend Frameworks'),
(15, 'Flask', 'Backend Frameworks'),
(16, 'Django', 'Backend Frameworks'),
(17, 'Machine Learning', 'Machine Learning & AI'),
(18, 'Deep Learning', 'Machine Learning & AI'),
(19, 'Scikit-Learn', 'Machine Learning & AI'),
(20, 'Pandas', 'Machine Learning & AI'),
(21, 'NumPy', 'Machine Learning & AI'),
(22, 'TensorFlow', 'Machine Learning & AI'),
(23, 'PyTorch', 'Machine Learning & AI'),
(24, 'Docker', 'DevOps & Cloud'),
(25, 'Kubernetes', 'DevOps & Cloud'),
(26, 'AWS', 'DevOps & Cloud'),
(27, 'Git', 'DevOps & Tools'),
(28, 'REST API', 'Web Architecture'),
(29, 'Data Analytics', 'Data Science & Analytics'),
(30, 'Natural Language Processing', 'Machine Learning & AI');
