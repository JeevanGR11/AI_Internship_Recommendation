"""
InternAI - Prerequisite-Aware Personalized Learning Roadmap Engine
Generates logical, dependency-ordered curriculum modules based on student verified competencies,
Phase 7 identified skill gaps, and target internship requirements.
"""

from typing import List, Dict, Any, Optional
from collections import defaultdict, deque

# Curated Technical Curriculum Knowledge Base with Real Documentation Links & Exercises
CURRICULUM_KNOWLEDGE_BASE = {
    'html': {
        'canonical_name': 'HTML5',
        'category': 'Web Frontend',
        'base_rank': 10,
        'prerequisites': [],
        'topic_title': 'HTML5 Semantics & Web Foundations',
        'description': 'Master modern HTML5 semantic elements, accessibility (a11y), form validation, and responsive structure.',
        'learning_objectives': [
            'Understand document structure, DOM hierarchy, and semantic elements (<header>, <nav>, <main>, <section>).',
            'Implement accessible input fields with client-side form validation attributes.',
            'Incorporate multimedia assets, audio/video elements, and SEO meta tags.'
        ],
        'estimated_duration_hours': 8,
        'practical_exercise': 'Build a semantic multi-page portfolio layout following modern W3C standards with zero CSS.',
        'resources': [
            {'title': 'MDN Web Docs: HTML Basics & Semantics', 'url': 'https://developer.mozilla.org/en-US/docs/Learn/HTML', 'resource_type': 'Official Documentation'},
            {'title': 'W3C HTML5 Specification & Best Practices', 'url': 'https://www.w3.org/standards/webdesign/htmlcss', 'resource_type': 'Reference Manual'}
        ]
    },
    'css': {
        'canonical_name': 'CSS3',
        'category': 'Web Frontend',
        'base_rank': 20,
        'prerequisites': ['html'],
        'topic_title': 'CSS3 Styling, Flexbox & Responsive Layouts',
        'description': 'Design modern, mobile-first responsive interfaces using CSS Grid, Flexbox, media queries, and CSS variables.',
        'learning_objectives': [
            'Master the CSS box model, margins, padding, borders, and position attributes.',
            'Build responsive layouts using Flexbox axes and CSS Grid template columns.',
            'Implement CSS variables, transitions, hover transformations, and mobile media queries.'
        ],
        'estimated_duration_hours': 10,
        'practical_exercise': 'Create a responsive, mobile-first pricing grid with hover animations and dark/light CSS variables.',
        'resources': [
            {'title': 'MDN Web Docs: CSS Layouts & Flexbox', 'url': 'https://developer.mozilla.org/en-US/docs/Learn/CSS', 'resource_type': 'Official Documentation'},
            {'title': 'CSS-Tricks: Complete Guide to Flexbox & Grid', 'url': 'https://css-tricks.com/snippets/css/a-guide-to-flexbox/', 'resource_type': 'Interactive Guide'}
        ]
    },
    'javascript': {
        'canonical_name': 'JavaScript',
        'category': 'Web Frontend',
        'base_rank': 30,
        'prerequisites': ['html', 'css'],
        'topic_title': 'Modern JavaScript (ES6+) & DOM Manipulation',
        'description': 'Develop dynamic, asynchronous web applications with closures, async/await, Fetch API, and event handling.',
        'learning_objectives': [
            'Understand ES6+ syntax: let/const, arrow functions, destructuring, template literals, and rest/spread.',
            'Manipulate DOM nodes dynamically, listen for user events, and manage browser state.',
            'Handle asynchronous workflows using Promises, async/await, and the Fetch API.'
        ],
        'estimated_duration_hours': 18,
        'practical_exercise': 'Develop an interactive search filter that fetches remote JSON data and dynamically renders cards without page reload.',
        'resources': [
            {'title': 'MDN Web Docs: JavaScript Guide & Reference', 'url': 'https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide', 'resource_type': 'Official Documentation'},
            {'title': 'JavaScript.info: The Modern JavaScript Tutorial', 'url': 'https://javascript.info/', 'resource_type': 'Tutorial'}
        ]
    },
    'git': {
        'canonical_name': 'Git',
        'category': 'Version Control & Collaboration',
        'base_rank': 35,
        'prerequisites': [],
        'topic_title': 'Git Version Control & Collaborative GitHub Workflows',
        'description': 'Master branch management, pull requests, merge conflict resolution, commit hygiene, and remote repository syncing.',
        'learning_objectives': [
            'Initialize repositories, stage changes, commit with semantic messages, and inspect history logs.',
            'Create, switch, merge feature branches, and resolve three-way merge conflicts.',
            'Collaborate on GitHub with pull requests, branch protection rules, and remote sync (fetch/pull/push).'
        ],
        'estimated_duration_hours': 6,
        'practical_exercise': 'Create a feature branch, resolve a simulated merge conflict with main, and push a verified pull request.',
        'resources': [
            {'title': 'Git SCM: Pro Git Book (Official)', 'url': 'https://git-scm.com/book/en/v2', 'resource_type': 'Official Documentation'},
            {'title': 'GitHub Docs: Collaborating with Pull Requests', 'url': 'https://docs.github.com/en/pull-requests', 'resource_type': 'Interactive Guide'}
        ]
    },
    'react': {
        'canonical_name': 'React.js',
        'category': 'Frontend Frameworks',
        'base_rank': 60,
        'prerequisites': ['javascript', 'html', 'css'],
        'topic_title': 'React.js Component Architecture & Hooks',
        'description': 'Build reactive single-page applications utilizing functional components, useState, useEffect, props, and custom hooks.',
        'learning_objectives': [
            'Understand JSX syntax, component composition, virtual DOM reconciliation, and props passing.',
            'Manage local component state with useState, and handle side effects and API data fetching with useEffect.',
            'Implement reusable custom hooks and understand unidirectional data flow.'
        ],
        'estimated_duration_hours': 22,
        'practical_exercise': 'Build an internship dashboard widget with reactive state, category filters, and live search.',
        'resources': [
            {'title': 'React.dev: Quick Start & Interactive Tutorials', 'url': 'https://react.dev/learn', 'resource_type': 'Official Documentation'},
            {'title': 'React Documentation: Built-in React Hooks', 'url': 'https://react.dev/reference/react', 'resource_type': 'Reference Manual'}
        ]
    },
    'python': {
        'canonical_name': 'Python',
        'category': 'Programming Languages',
        'base_rank': 15,
        'prerequisites': [],
        'topic_title': 'Core Python & Object-Oriented Programming',
        'description': 'Master Python syntax, collections (lists, dicts, sets, tuples), exception handling, OOP classes, and modular packaging.',
        'learning_objectives': [
            'Write clean PEP 8 compliant code with list/dictionary comprehensions and generator expressions.',
            'Implement Object-Oriented designs using classes, inheritance, dunder methods, and encapsulation.',
            'Manage file I/O, error handling, virtual environments, and pip dependencies.'
        ],
        'estimated_duration_hours': 16,
        'practical_exercise': 'Create a CLI utility that parses CSV dataset records, validates rows, and outputs summary statistics.',
        'resources': [
            {'title': 'Python.org: The Python Tutorial (Official Docs)', 'url': 'https://docs.python.org/3/tutorial/', 'resource_type': 'Official Documentation'},
            {'title': 'Real Python: Object-Oriented Programming in Python', 'url': 'https://realpython.com/python3-object-oriented-programming/', 'resource_type': 'Tutorial'}
        ]
    },
    'sql': {
        'canonical_name': 'SQL',
        'category': 'Databases',
        'base_rank': 25,
        'prerequisites': [],
        'topic_title': 'Relational Database Design & SQL Querying',
        'description': 'Design normalized relational schemas and write complex SQL queries utilizing JOINs, aggregations, and subqueries.',
        'learning_objectives': [
            'Design tables with Primary Keys, Foreign Keys, constraints, and normalization (1NF, 2NF, 3NF).',
            'Write multi-table queries with INNER, LEFT, and FULL OUTER JOINs.',
            'Perform data analysis with GROUP BY, HAVING, aggregate functions, and window functions.'
        ],
        'estimated_duration_hours': 12,
        'practical_exercise': 'Design an internship application database schema and write queries to find candidates with >80% match scores.',
        'resources': [
            {'title': 'PostgreSQL / MySQL Tutorial Documentation', 'url': 'https://dev.mysql.com/doc/refman/8.0/en/tutorial.html', 'resource_type': 'Official Documentation'},
            {'title': 'SQLBolt: Interactive Lessons on SQL Queries', 'url': 'https://sqlbolt.com/', 'resource_type': 'Interactive Guide'}
        ]
    },
    'flask': {
        'canonical_name': 'Flask',
        'category': 'Backend Frameworks',
        'base_rank': 50,
        'prerequisites': ['python'],
        'topic_title': 'RESTful Web APIs with Flask & SQLAlchemy',
        'description': 'Construct modular REST services using Flask blueprints, request routing, session authentication, and SQLAlchemy ORM.',
        'learning_objectives': [
            'Architect clean web applications using Flask Blueprints and application factories.',
            'Connect to relational databases with Flask-SQLAlchemy and model relationships.',
            'Implement RESTful JSON endpoints, session authentication, and input validation.'
        ],
        'estimated_duration_hours': 14,
        'practical_exercise': 'Build a RESTful CRUD microservice that registers users, authenticates sessions, and exposes student profiles.',
        'resources': [
            {'title': 'Flask Documentation: Quickstart & Blueprints', 'url': 'https://flask.palletsprojects.com/en/latest/', 'resource_type': 'Official Documentation'},
            {'title': 'SQLAlchemy 2.0 Unified Documentation', 'url': 'https://docs.sqlalchemy.org/en/20/', 'resource_type': 'Reference Manual'}
        ]
    },
    'numpy': {
        'canonical_name': 'NumPy',
        'category': 'Data Science & Machine Learning',
        'base_rank': 30,
        'prerequisites': ['python'],
        'topic_title': 'Numerical Computing with NumPy N-Dimensional Arrays',
        'description': 'Accelerate mathematical and scientific computations using NumPy array vectorization, broadcasting, and indexing.',
        'learning_objectives': [
            'Create, reshape, and slice multi-dimensional ndarray objects efficiently.',
            'Apply vectorized operations and broadcasting rules to eliminate slow Python loops.',
            'Compute linear algebra dot products, norms, and statistical aggregates.'
        ],
        'estimated_duration_hours': 10,
        'practical_exercise': 'Compute cosine similarity and Euclidean distance matrices between feature vectors purely using NumPy vectorization.',
        'resources': [
            {'title': 'NumPy.org: NumPy User Guide & Quickstart', 'url': 'https://numpy.org/doc/stable/user/quickstart.html', 'resource_type': 'Official Documentation'},
            {'title': 'CS231n: Python NumPy Tutorial', 'url': 'https://cs231n.github.io/python-numpy-tutorial/', 'resource_type': 'Interactive Guide'}
        ]
    },
    'pandas': {
        'canonical_name': 'Pandas',
        'category': 'Data Science & Machine Learning',
        'base_rank': 35,
        'prerequisites': ['python', 'numpy'],
        'topic_title': 'Data Wrangling & Analysis with Pandas DataFrames',
        'description': 'Clean, transform, filter, and aggregate structured datasets using Series and DataFrames.',
        'learning_objectives': [
            'Load, inspect, and clean raw CSV/JSON data handling missing values (NaN) and incorrect types.',
            'Slice and filter records using boolean indexing, .loc, and .iloc selectors.',
            'Perform group-by aggregations, pivot tables, and join operations across DataFrames.'
        ],
        'estimated_duration_hours': 12,
        'practical_exercise': 'Clean a raw internship dataset with missing salaries and generate distribution statistics grouped by technical domain.',
        'resources': [
            {'title': 'Pandas Documentation: 10 Minutes to pandas', 'url': 'https://pandas.pydata.org/docs/user_guide/10min.html', 'resource_type': 'Official Documentation'},
            {'title': 'Kaggle: Pandas Data Cleaning Tutorial', 'url': 'https://www.kaggle.com/learn/pandas', 'resource_type': 'Tutorial'}
        ]
    },
    'scikit-learn': {
        'canonical_name': 'Scikit-Learn',
        'category': 'Data Science & Machine Learning',
        'base_rank': 55,
        'prerequisites': ['python', 'numpy', 'pandas'],
        'topic_title': 'Machine Learning Algorithms & Pipelines with Scikit-Learn',
        'description': 'Train supervised and unsupervised machine learning models, cross-validate performance, and build production pipelines.',
        'learning_objectives': [
            'Build preprocessing pipelines with TF-IDF vectorizers, StandardScaler, and OneHotEncoder.',
            'Train classification and regression models (Random Forest, Logistic Regression, SVM).',
            'Evaluate models using Confusion Matrices, Precision, Recall, F1-Score, and ROC-AUC curves.'
        ],
        'estimated_duration_hours': 20,
        'practical_exercise': 'Build a TF-IDF content-based internship matching pipeline with cosine similarity scoring.',
        'resources': [
            {'title': 'Scikit-Learn: Getting Started with ML Pipelines', 'url': 'https://scikit-learn.org/stable/getting_started.html', 'resource_type': 'Official Documentation'},
            {'title': 'Scikit-Learn User Guide: Supervised Learning', 'url': 'https://scikit-learn.org/stable/user_guide.html', 'resource_type': 'Reference Manual'}
        ]
    },
    'machine learning': {
        'canonical_name': 'Machine Learning',
        'category': 'Data Science & Machine Learning',
        'base_rank': 50,
        'prerequisites': ['python', 'numpy', 'pandas'],
        'topic_title': 'Machine Learning Fundamentals & Model Evaluation',
        'description': 'Understand foundational ML algorithms, bias-variance tradeoff, feature selection, and validation strategies.',
        'learning_objectives': [
            'Differentiate supervised, unsupervised, and reinforcement learning paradigms.',
            'Diagnose model underfitting and overfitting using learning curves and cross-validation.',
            'Understand gradient descent optimization, loss functions, and regularization (L1/L2).'
        ],
        'estimated_duration_hours': 18,
        'practical_exercise': 'Train and compare three classification models on a student placement dataset and select the optimal model via 5-fold CV.',
        'resources': [
            {'title': 'Google ML Crash Course: Core Machine Learning Concepts', 'url': 'https://developers.google.com/machine-learning/crash-course', 'resource_type': 'Interactive Guide'},
            {'title': 'Scikit-Learn ML Algorithm Cheatsheet', 'url': 'https://scikit-learn.org/stable/tutorial/machine_learning_map/index.html', 'resource_type': 'Official Documentation'}
        ]
    },
    'deep learning': {
        'canonical_name': 'Deep Learning',
        'category': 'Artificial Intelligence',
        'base_rank': 75,
        'prerequisites': ['python', 'numpy', 'machine learning'],
        'topic_title': 'Deep Neural Networks & Backpropagation Fundamentals',
        'description': 'Understand artificial neural network architectures, forward propagation, activation functions, and backpropagation.',
        'learning_objectives': [
            'Understand perceptrons, dense layers, activation functions (ReLU, Sigmoid, Softmax), and loss functions.',
            'Implement forward and backward propagation mechanisms and gradient descent optimizers (Adam, SGD).',
            'Apply regularization techniques including Dropout, Batch Normalization, and Early Stopping.'
        ],
        'estimated_duration_hours': 22,
        'practical_exercise': 'Construct a multi-layer neural network from scratch using NumPy to classify handwritten digits.',
        'resources': [
            {'title': 'DeepLearning.AI: Neural Networks and Deep Learning Course Reference', 'url': 'https://www.deeplearning.ai/', 'resource_type': 'Tutorial'},
            {'title': 'PyTorch Deep Learning with Python Tutorials', 'url': 'https://pytorch.org/tutorials/beginner/deep_learning_60min_blitz.html', 'resource_type': 'Official Documentation'}
        ]
    },
    'tensorflow': {
        'canonical_name': 'TensorFlow',
        'category': 'Artificial Intelligence',
        'base_rank': 80,
        'prerequisites': ['python', 'numpy', 'deep learning'],
        'topic_title': 'TensorFlow & Keras Production Model Architectures',
        'description': 'Train convolutional and recurrent deep learning models using Keras Sequential and Functional APIs.',
        'learning_objectives': [
            'Build and compile neural architectures using tf.keras Sequential and Functional APIs.',
            'Train models with TensorBoard visualization, checkpoint callbacks, and learning rate schedules.',
            'Save model weights and export SavedModel artifacts for web inference.'
        ],
        'estimated_duration_hours': 20,
        'practical_exercise': 'Train a Convolutional Neural Network (CNN) with TensorFlow for image recognition with >90% validation accuracy.',
        'resources': [
            {'title': 'TensorFlow.org: TensorFlow 2.0 Tutorials & Guide', 'url': 'https://www.tensorflow.org/tutorials', 'resource_type': 'Official Documentation'},
            {'title': 'Keras.io: Simple, Flexible, Powerful Deep Learning', 'url': 'https://keras.io/getting_started/', 'resource_type': 'Interactive Guide'}
        ]
    },
    'pytorch': {
        'canonical_name': 'PyTorch',
        'category': 'Artificial Intelligence',
        'base_rank': 80,
        'prerequisites': ['python', 'numpy', 'deep learning'],
        'topic_title': 'PyTorch Deep Learning & Dynamic Computational Graphs',
        'description': 'Implement custom neural layers, loss functions, autograd backpropagation, and DataLoader pipelines with PyTorch.',
        'learning_objectives': [
            'Master PyTorch tensors, autograd gradient tracking, and GPU hardware acceleration (CUDA).',
            'Subclass torch.nn.Module to implement custom architectures, forward passes, and training loops.',
            'Manage batching and data augmentation using torch.utils.data.Dataset and DataLoader.'
        ],
        'estimated_duration_hours': 22,
        'practical_exercise': 'Implement a custom PyTorch training loop with Adam optimizer and validation step for tabular classification.',
        'resources': [
            {'title': 'PyTorch.org: Official Tutorials & 60-Minute Blitz', 'url': 'https://pytorch.org/tutorials/', 'resource_type': 'Official Documentation'},
            {'title': 'PyTorch Documentation: torch.nn and autograd', 'url': 'https://pytorch.org/docs/stable/nn.html', 'resource_type': 'Reference Manual'}
        ]
    },
    'natural language processing': {
        'canonical_name': 'Natural Language Processing',
        'category': 'Artificial Intelligence',
        'base_rank': 85,
        'prerequisites': ['python', 'machine learning'],
        'topic_title': 'NLP Text Processing, Embeddings & Language Modeling',
        'description': 'Extract semantic entities, parse unstructured text, generate token embeddings, and build NLP classifiers.',
        'learning_objectives': [
            'Tokenize text, remove stop words, stem/lemmatize words, and extract named entities (NER).',
            'Generate TF-IDF matrices and word embeddings (Word2Vec, FastText).',
            'Build text classification models for resume parsing and document matching.'
        ],
        'estimated_duration_hours': 18,
        'practical_exercise': 'Build a keyword and entity extraction engine that parses PDF resumes and extracts candidate skill profiles.',
        'resources': [
            {'title': 'NLTK Documentation: Natural Language Toolkit Book', 'url': 'https://www.nltk.org/book/', 'resource_type': 'Official Documentation'},
            {'title': 'spaCy: Industrial-Strength NLP in Python', 'url': 'https://spacy.io/usage/spacy-101', 'resource_type': 'Interactive Guide'}
        ]
    },
    'docker': {
        'canonical_name': 'Docker',
        'category': 'DevOps & Cloud Computing',
        'base_rank': 70,
        'prerequisites': ['linux', 'git'],
        'topic_title': 'Docker Containerization & Microservice Deployment',
        'description': 'Package backend applications and ML models into portable, lightweight containers using Dockerfiles and compose.',
        'learning_objectives': [
            'Understand container vs virtual machine isolation, layers, images, and registries.',
            'Write multi-stage Dockerfiles optimizing image size and runtime security.',
            'Orchestrate multi-container applications (Flask API + MySQL DB) using Docker Compose.'
        ],
        'estimated_duration_hours': 12,
        'practical_exercise': 'Containerize a Flask REST application with MySQL database service using a reproducible docker-compose.yml file.',
        'resources': [
            {'title': 'Docker Docs: Get Started with Containers & Dockerfile', 'url': 'https://docs.docker.com/get-started/', 'resource_type': 'Official Documentation'},
            {'title': 'Docker Compose Documentation & Networking', 'url': 'https://docs.docker.com/compose/', 'resource_type': 'Reference Manual'}
        ]
    },
    'linux': {
        'canonical_name': 'Linux',
        'category': 'DevOps & Systems',
        'base_rank': 20,
        'prerequisites': [],
        'topic_title': 'Linux Command-Line Essentials & Shell Scripting',
        'description': 'Master bash navigation, permission models (chmod/chown), process monitoring, package management, and automation scripts.',
        'learning_objectives': [
            'Navigate filesystems, inspect processes (top, ps, kill), and manage system services with systemctl.',
            'Configure file permissions, SSH keys, environment variables, and user accounts.',
            'Write automated bash scripts for data backup, scheduled cron jobs, and application startup.'
        ],
        'estimated_duration_hours': 10,
        'practical_exercise': 'Write an automated bash script that checks if MySQL is running, captures disk usage, and logs status to a file.',
        'resources': [
            {'title': 'Linux Foundation: Introduction to Linux Guide', 'url': 'https://www.linux.org/forums/#linux-tutorials.122', 'resource_type': 'Tutorial'},
            {'title': 'Ubuntu Documentation: Command Line for Beginners', 'url': 'https://ubuntu.com/tutorials/command-line-for-beginners', 'resource_type': 'Official Documentation'}
        ]
    },
    'rest api': {
        'canonical_name': 'REST API',
        'category': 'Backend Engineering',
        'base_rank': 40,
        'prerequisites': ['python'],
        'topic_title': 'RESTful API Architecture & Endpoint Design',
        'description': 'Design idempotent REST services, HTTP verbs, status codes, JSON payloads, and stateless authentication.',
        'learning_objectives': [
            'Understand HTTP methods (GET, POST, PUT, PATCH, DELETE) and standard HTTP response status codes.',
            'Design clean URI naming conventions, resource filtering, pagination, and sorting parameters.',
            'Handle JSON serialization, error handling, CORS headers, and API documentation.'
        ],
        'estimated_duration_hours': 8,
        'practical_exercise': 'Design an API contract for an internship portal and implement OpenAPI / Swagger compatible JSON endpoints.',
        'resources': [
            {'title': 'MDN Web Docs: Overview of HTTP & REST Concepts', 'url': 'https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview', 'resource_type': 'Official Documentation'},
            {'title': 'RESTful API Design Best Practices (GitHub Guide)', 'url': 'https://restfulapi.net/', 'resource_type': 'Interactive Guide'}
        ]
    }
}

class LearningRoadmapGenerator:
    """
    Prerequisite-aware, dependency-respecting roadmap generation engine.
    Organizes missing skills into a logical step-by-step curriculum with realistic timelines.
    """

    def __init__(self):
        self.curriculum = CURRICULUM_KNOWLEDGE_BASE

    def _normalize_name(self, name: str) -> str:
        if not name:
            return ""
        clean = name.strip().lower()
        # Aliases
        if 'react' in clean:
            return 'react'
        if 'html' in clean:
            return 'html'
        if 'css' in clean:
            return 'css'
        if 'js' in clean or 'javascript' in clean:
            return 'javascript'
        if 'scikit' in clean or 'sklearn' in clean:
            return 'scikit-learn'
        if 'torch' in clean:
            return 'pytorch'
        if 'tensorflow' in clean or 'keras' in clean:
            return 'tensorflow'
        if 'nlp' in clean or 'natural language' in clean:
            return 'natural language processing'
        if 'docker' in clean:
            return 'docker'
        if 'linux' in clean:
            return 'linux'
        if 'api' in clean or 'rest' in clean:
            return 'rest api'
        if 'postgres' in clean or 'mysql' in clean or 'database' in clean:
            return 'sql'
        return clean

    def _get_skill_metadata(self, raw_skill_name: str) -> Dict[str, Any]:
        norm = self._normalize_name(raw_skill_name)
        if norm in self.curriculum:
            meta = dict(self.curriculum[norm])
            return meta

        # Fallback for unmapped skills
        return {
            'canonical_name': raw_skill_name.strip(),
            'category': 'Technical Skills',
            'base_rank': 50,
            'prerequisites': [],
            'topic_title': f"{raw_skill_name.strip()} Applied Practical Mastery",
            'description': f"Develop core practical competencies and industry problem-solving workflows using {raw_skill_name.strip()}.",
            'learning_objectives': [
                f"Master fundamental concepts and architectural conventions of {raw_skill_name.strip()}.",
                f"Apply best practices and industry design patterns using {raw_skill_name.strip()}.",
                f"Build a production-ready portfolio project showcasing {raw_skill_name.strip()}."
            ],
            'estimated_duration_hours': 12,
            'practical_exercise': f"Build a functional module applying {raw_skill_name.strip()} to solve a real-world scenario.",
            'resources': [
                {
                    'title': f"{raw_skill_name.strip()} Official Documentation & Community Guide",
                    'url': f"https://www.google.com/search?q={raw_skill_name.strip()}+official+documentation",
                    'resource_type': 'Official Documentation'
                }
            ]
        }

    def order_skills_by_prerequisites(
        self,
        missing_skills: List[Dict[str, Any]],
        acquired_skills: List[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Organizes missing skills into a strict dependency-aware learning sequence.
        If skill A requires skill B, B is sequenced before A.
        Independent skills are sorted by base curriculum rank and priority (High before Medium/Low).
        """
        acquired_set = set(self._normalize_name(s) for s in (acquired_skills or []))

        # Prepare items with metadata
        item_list = []
        for s in missing_skills:
            if isinstance(s, dict):
                raw_name = s.get('name', '')
                priority = s.get('priority_level', 'High' if s.get('is_mandatory', True) else 'Medium')
                skill_id = s.get('skill_id')
            else:
                raw_name = str(s)
                priority = 'High'
                skill_id = None

            norm_name = self._normalize_name(raw_name)
            meta = self._get_skill_metadata(raw_name)

            item_list.append({
                'raw_name': raw_name,
                'norm_name': norm_name,
                'priority': priority,
                'skill_id': skill_id,
                'meta': meta
            })

        # Build dependency graph among missing skills
        norm_map = {item['norm_name']: item for item in item_list}
        all_missing_norms = set(norm_map.keys())

        # In-degree and adjacency list
        in_degree = {k: 0 for k in all_missing_norms}
        adj = defaultdict(list)

        for norm, item in norm_map.items():
            prereqs = item['meta'].get('prerequisites', [])
            for p in prereqs:
                p_norm = self._normalize_name(p)
                # If prerequisite is ALSO missing, it must come before this skill
                if p_norm in all_missing_norms and p_norm != norm:
                    adj[p_norm].append(norm)
                    in_degree[norm] += 1

        # Priority weight mapping
        p_weights = {'High': 0, 'Medium': 1, 'Low': 2}

        # Topological sort with multi-level tie-breaking:
        # 1. in_degree == 0
        # 2. base_rank in curriculum
        # 3. priority weight (High before Medium)
        ordered_norms = []
        ready_queue = [k for k, deg in in_degree.items() if deg == 0]

        while ready_queue:
            # Sort ready queue: lowest base_rank first, then High priority first
            ready_queue.sort(key=lambda k: (
                norm_map[k]['meta']['base_rank'],
                p_weights.get(norm_map[k]['priority'], 1)
            ))
            curr = ready_queue.pop(0)
            ordered_norms.append(curr)

            for neighbor in adj[curr]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    ready_queue.append(neighbor)

        # Handle any cycles gracefully by appending remaining items
        for k in all_missing_norms:
            if k not in ordered_norms:
                ordered_norms.append(k)

        # Assemble final ordered items
        ordered_result = [norm_map[k] for k in ordered_norms]
        return ordered_result

    def generate_roadmap(
        self,
        student_data: Dict[str, Any],
        gap_report: Dict[str, Any],
        internship_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generates the complete, structured learning roadmap:
        - Target Internship Title & Company
        - Target Job Role
        - Total Missing Skills
        - Total Modules
        - Estimated Total Duration (hours & weeks)
        - Prerequisite-aware Ordered Learning Modules
        - Credible Documentation & Practical Exercises
        """
        missing_skills = gap_report.get('missing_skills', []) or gap_report.get('prioritized_gaps', [])
        acquired_skills = [s['name'] if isinstance(s, dict) else str(s) for s in gap_report.get('matched_skills', [])]

        title = internship_data.get('title') or gap_report.get('internship_title') or 'Target Internship'
        company = internship_data.get('company') or gap_report.get('company') or 'Hiring Company'
        role = internship_data.get('domain') or gap_report.get('domain') or 'Technology Specialist'

        # If candidate has 0 missing skills, generate mastery/advanced polish roadmap
        if not missing_skills:
            return {
                'roadmap_title': f"Career Acceleration Roadmap for {title}",
                'target_internship': title,
                'company': company,
                'target_role': role,
                'total_missing_skills': 0,
                'total_modules': 0,
                'estimated_total_hours': 0,
                'estimated_remaining_hours': 0,
                'completion_percentage': 100.0,
                'modules': [],
                'status': 'Fully Qualified'
            }

        # Sequence missing skills
        ordered_items = self.order_skills_by_prerequisites(missing_skills, acquired_skills)

        modules = []
        total_hours = 0

        for idx, item in enumerate(ordered_items, start=1):
            meta = item['meta']
            hours = meta.get('estimated_duration_hours', 12)
            total_hours += hours

            # The very first module can start 'In Progress', subsequent 'Pending'
            mod_status = 'In Progress' if idx == 1 else 'Pending'

            prereqs_str = ", ".join(meta.get('prerequisites', [])) or 'None (Foundational)'

            modules.append({
                'module_order': idx,
                'skill_id': item['skill_id'],
                'skill_name': meta['canonical_name'],
                'topic_name': f"Module {idx}: {meta['topic_title']}",
                'description': meta['description'],
                'learning_objectives': meta['learning_objectives'],
                'prerequisites': prereqs_str,
                'priority': item['priority'],
                'estimated_duration_hours': hours,
                'practical_exercise': meta['practical_exercise'],
                'status': mod_status,
                'resources': meta['resources']
            })

        roadmap_name = f"Personalized Learning Roadmap: {title}"

        return {
            'roadmap_title': roadmap_name,
            'target_internship': title,
            'company': company,
            'target_role': role,
            'total_missing_skills': len(missing_skills),
            'total_modules': len(modules),
            'estimated_total_hours': total_hours,
            'estimated_remaining_hours': total_hours - (modules[0]['estimated_duration_hours'] // 2 if modules else 0),
            'completion_percentage': round((50.0 / (len(modules) * 100.0)) * 100.0, 1) if modules else 0.0,
            'modules': modules
        }
