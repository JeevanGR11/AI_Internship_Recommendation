"""
InternAI - ML TF-IDF Vectorizer Module
Builds bag-of-words and n-gram term frequency-inverse document frequency representations.
"""

from typing import List, Dict, Any
from sklearn.feature_extraction.text import TfidfVectorizer
import scipy.sparse as sp

class TFIDFVectorizerEngine:
    def __init__(self, max_features: int = 5000, ngram_range: tuple = (1, 2)):
        self.vectorizer = TfidfVectorizer(
            stop_words='english',
            ngram_range=ngram_range,
            max_features=max_features,
            sublinear_tf=True
        )

    @staticmethod
    def build_student_document(skills: List[str], career_interests: str = "", department: str = "") -> str:
        """
        Synthesizes a rich textual document representing student capabilities and ambitions.
        """
        skills_text = " ".join(skills) if skills else ""
        doc = f"{skills_text} {skills_text} {career_interests} {department}".strip()
        return doc

    @staticmethod
    def build_internship_document(internship: Dict[str, Any]) -> str:
        """
        Synthesizes a rich textual document representing internship requirements and description.
        """
        title = internship.get('title', '')
        domain = internship.get('domain', '')
        req_skills = " ".join(internship.get('required_skills', [])) if isinstance(internship.get('required_skills'), list) else str(internship.get('required_skills', ''))
        description = internship.get('description', '')
        
        # Emphasize title and required skills
        doc = f"{title} {domain} {req_skills} {req_skills} {description}".strip()
        return doc

    def fit_transform(self, documents: List[str]) -> sp.csr_matrix:
        """Fits vocabulary and returns sparse document-term matrix."""
        return self.vectorizer.fit_transform(documents)

    def transform(self, documents: List[str]) -> sp.csr_matrix:
        """Transforms documents using fitted vocabulary."""
        return self.vectorizer.transform(documents)
