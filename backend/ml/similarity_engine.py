"""
InternAI - ML Cosine Similarity Engine
Computes angular similarity between high-dimensional sparse student and internship vectors.
"""

from typing import List
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import scipy.sparse as sp

class SimilarityEngine:
    @staticmethod
    def compute_similarity(student_vector: sp.csr_matrix, internship_vectors: sp.csr_matrix) -> np.ndarray:
        """
        Computes cosine similarity between a single student vector (1 x D)
        and an array of internship vectors (N x D).
        Returns a 1D numpy array of shape (N,) with scores in [0.0, 1.0].
        """
        if student_vector.shape[0] == 0 or internship_vectors.shape[0] == 0:
            return np.array([], dtype=float)

        sim_matrix = cosine_similarity(student_vector, internship_vectors)
        scores = sim_matrix[0]
        # Clip any floating-point imprecision to strict [0.0, 1.0] range
        return np.clip(scores, 0.0, 1.0)
