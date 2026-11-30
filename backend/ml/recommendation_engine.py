"""
InternAI - Primary Machine Learning Recommendation Engine
Orchestrates TF-IDF vectorization, Cosine Similarity computation,
weighted multi-criteria scoring, and final internship ranking.
"""

from typing import List, Dict, Any
from .tfidf_vectorizer import TFIDFVectorizerEngine
from .similarity_engine import SimilarityEngine
from .scoring_engine import ScoringEngine
from .internship_ranker import InternshipRanker

class RecommendationEngine:
    def __init__(self):
        self.vectorizer_engine = TFIDFVectorizerEngine()
        self.similarity_engine = SimilarityEngine()
        self.scoring_engine = ScoringEngine()
        self.ranker = InternshipRanker()

    def generate_recommendations(
        self,
        student_skills: List[str],
        student_profile: Dict[str, Any],
        internships: List[Dict[str, Any]],
        filters: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """
        Runs the full Machine Learning recommendation pipeline:
        1. Synthesizes student text document
        2. Synthesizes internship text documents
        3. Computes TF-IDF sparse matrices
        4. Calculates Cosine Similarity array
        5. Computes multi-criteria weighted scoring (skills coverage, semantic similarity, domain, education)
        6. Applies ranker and filters
        """
        if not internships:
            return []

        # 1. Synthesize student document
        career_interest = student_profile.get('career_interest') or student_profile.get('target_role') or ''
        department = student_profile.get('department') or student_profile.get('major') or ''
        student_doc = self.vectorizer_engine.build_student_document(
            skills=student_skills,
            career_interests=career_interest,
            department=department
        )

        # 2. Synthesize internship documents
        internship_docs = [
            self.vectorizer_engine.build_internship_document(item)
            for item in internships
        ]

        # 3. Vectorize with TF-IDF
        all_docs = [student_doc] + internship_docs
        tfidf_matrix = self.vectorizer_engine.fit_transform(all_docs)

        student_vector = tfidf_matrix[0:1]
        internship_vectors = tfidf_matrix[1:]

        # 4. Compute Cosine Similarities
        similarity_scores = self.similarity_engine.compute_similarity(student_vector, internship_vectors)

        # 5. Calculate Weighted Scores & Explanations
        scored_internships = []
        for idx, internship in enumerate(internships):
            sim_score = float(similarity_scores[idx]) if idx < len(similarity_scores) else 0.0
            
            score_data = self.scoring_engine.calculate_score(
                student_skills=student_skills,
                student_profile=student_profile,
                internship=internship,
                tfidf_similarity=sim_score
            )

            scored_item = {
                'internship_id': internship.get('id'),
                'internship': internship,
                'final_match_score': score_data['final_match_score'],
                'similarity_score': score_data['tfidf_similarity'],
                'skill_coverage_percentage': score_data['skill_coverage_percentage'],
                'matched_skills': score_data['matched_skills'],
                'missing_skills': score_data['missing_skills'],
                'matched_skills_count': len(score_data['matched_skills']),
                'missing_skills_count': len(score_data['missing_skills']),
                'explanation': score_data['explanation']
            }
            scored_internships.append(scored_item)

        # 6. Apply Ranker and Filtering
        filters = filters or {}
        ranked_results = self.ranker.filter_and_rank(
            scored_internships=scored_internships,
            search_query=filters.get('search_query'),
            domain_filter=filters.get('domain'),
            location_filter=filters.get('location'),
            type_filter=filters.get('type'),
            min_score=filters.get('min_score', 0.0),
            sort_by=filters.get('sort_by', 'score_desc')
        )

        return ranked_results
