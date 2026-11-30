"""
InternAI - Technical Skill Taxonomy & Dictionary
Defines standard skill categories, canonical skill names, and synonym mappings for NLP extraction.
"""

SKILLS_DICTIONARY = {
    'Programming Languages': [
        'Python', 'Java', 'C', 'C++', 'C#', 'JavaScript', 'TypeScript', 
        'PHP', 'SQL', 'R', 'Go', 'Rust', 'Ruby', 'Swift', 'Kotlin', 'Scala'
    ],
    'Web Development': [
        'HTML', 'HTML5', 'CSS', 'CSS3', 'Bootstrap', 'Tailwind CSS', 
        'React.js', 'Angular', 'Vue.js', 'Next.js', 'Sass', 'jQuery'
    ],
    'Backend Frameworks': [
        'Node.js', 'Express.js', 'Flask', 'Django', 'FastAPI', 
        'Spring Boot', 'ASP.NET', 'Ruby on Rails', 'Laravel'
    ],
    'Databases': [
        'MySQL', 'PostgreSQL', 'MongoDB', 'SQLite', 'Oracle', 
        'Redis', 'Cassandra', 'DynamoDB', 'Firebase'
    ],
    'Machine Learning & AI': [
        'Machine Learning', 'Deep Learning', 'Scikit-Learn', 'TensorFlow', 
        'PyTorch', 'Keras', 'Pandas', 'NumPy', 'Natural Language Processing', 
        'Computer Vision', 'OpenCV', 'NLTK', 'spaCy', 'Data Science', 
        'Data Analytics', 'Matplotlib', 'Seaborn', 'XGBoost', 'LightGBM'
    ],
    'Cloud & DevOps': [
        'AWS', 'Google Cloud Platform', 'Microsoft Azure', 'Docker', 
        'Kubernetes', 'Git', 'GitHub', 'Linux', 'CI/CD', 'Jenkins', 
        'Terraform', 'Ansible'
    ],
    'Web Architecture & Other': [
        'REST API', 'GraphQL', 'Microservices', 'Object-Oriented Programming', 
        'Agile', 'Scrum', 'Data Structures', 'Algorithms'
    ]
}

# Synonym and Alias Mappings (normalized lowercase -> Canonical Name)
SKILL_ALIASES = {
    'react': 'React.js',
    'reactjs': 'React.js',
    'react.js': 'React.js',
    'node': 'Node.js',
    'nodejs': 'Node.js',
    'node.js': 'Node.js',
    'express': 'Express.js',
    'expressjs': 'Express.js',
    'express.js': 'Express.js',
    'vue': 'Vue.js',
    'vuejs': 'Vue.js',
    'vue.js': 'Vue.js',
    'nextjs': 'Next.js',
    'next.js': 'Next.js',
    'postgres': 'PostgreSQL',
    'postgresql': 'PostgreSQL',
    'mongo': 'MongoDB',
    'mongodb': 'MongoDB',
    'sklearn': 'Scikit-Learn',
    'scikit learn': 'Scikit-Learn',
    'scikit-learn': 'Scikit-Learn',
    'tf': 'TensorFlow',
    'tensorflow': 'TensorFlow',
    'nlp': 'Natural Language Processing',
    'natural language processing': 'Natural Language Processing',
    'cv': 'Computer Vision',
    'computer vision': 'Computer Vision',
    'ml': 'Machine Learning',
    'machine learning': 'Machine Learning',
    'dl': 'Deep Learning',
    'deep learning': 'Deep Learning',
    'k8s': 'Kubernetes',
    'kubernetes': 'Kubernetes',
    'gcp': 'Google Cloud Platform',
    'google cloud': 'Google Cloud Platform',
    'azure': 'Microsoft Azure',
    'microsoft azure': 'Microsoft Azure',
    'rest': 'REST API',
    'restful': 'REST API',
    'rest api': 'REST API',
    'restful api': 'REST API',
    'rest apis': 'REST API',
    'html': 'HTML5',
    'html5': 'HTML5',
    'css': 'CSS3',
    'css3': 'CSS3',
    'spring': 'Spring Boot',
    'springboot': 'Spring Boot',
    'spring boot': 'Spring Boot'
}

def get_skill_category(skill_name: str) -> str:
    """Returns the primary category for a given canonical skill name."""
    for category, skills in SKILLS_DICTIONARY.items():
        if skill_name in skills:
            return category
    return 'Technical Skills'

def get_all_canonical_skills() -> list:
    """Returns a flat list of all canonical skills across all categories."""
    canonical = []
    for skills in SKILLS_DICTIONARY.values():
        canonical.extend(skills)
    return sorted(list(set(canonical)))
