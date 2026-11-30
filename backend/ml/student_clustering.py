"""
InternAI - Student Clustering Module
Applies K-Means clustering to discover skill patterns and categorize students into peer cohorts.
"""

from typing import List, Dict, Any
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import MultiLabelBinarizer

class StudentClustering:
    def __init__(self, n_clusters: int = 4):
        self.n_clusters = n_clusters
        self.mlb = MultiLabelBinarizer()
        self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)

    def fit_and_cluster(self, student_skill_profiles: List[List[str]]) -> List[int]:
        """
        Transforms skill lists to binary feature vectors and clusters students.
        """
        if len(student_skill_profiles) < self.n_clusters:
            # Fallback if insufficient samples
            return [0] * len(student_skill_profiles)

        binary_matrix = self.mlb.fit_transform(student_skill_profiles)
        cluster_labels = self.kmeans.fit_predict(binary_matrix)
        return list(cluster_labels)
