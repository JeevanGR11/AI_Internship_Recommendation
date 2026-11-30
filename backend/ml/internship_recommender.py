"""
InternAI - ML Internship Recommender Engine
Computes Cosine Similarity between student skill/interest vectors and internship requirements using TF-IDF.
"""

from typing import List, Dict, Any
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

class InternshipRecommender:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(stop_words='english')

    def calculate_recommendations(
        self, 
        student_skills: List[str], 
        internships: List[Dict[str, Any]], 
        top_n: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Calculates cosine similarity matching scores between student skill set and internships.
        """
        if not internships:
            return []

        student_doc = " ".join(student_skills)
        internship_docs = [
            f"{item.get('title', '')} {item.get('required_skills', '')} {item.get('description', '')}"
            for item in internships
        ]

        all_docs = [student_doc] + internship_docs
        tfidf_matrix = self.vectorizer.fit_transform(all_docs)

        # Calculate cosine similarity of student (index 0) with all internships
        similarities = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:])[0]

        ranked_results = []
        for idx, score in enumerate(similarities):
            internship = dict(internships[idx])
            match_percentage = round(float(score) * 100, 2)
            internship['match_score'] = match_percentage
            internship['similarity_score'] = round(float(score), 4)
            ranked_results.append(internship)

        ranked_results.sort(key=lambda x: x['match_score'], reverse=True)
        return ranked_results[:top_n]
