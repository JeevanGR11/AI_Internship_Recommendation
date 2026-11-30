"""
InternAI - ML Weighted Scoring & Explanation Engine
Implements transparent multi-criteria ranking for internship matching.

Scoring Formula:
Final Score (0 - 100%) =
    (Skill Coverage % * 0.40) +
    (TF-IDF Cosine Similarity % * 0.30) +
    (Career Domain Alignment % * 0.20) +
    (Education Compatibility % * 0.10)
"""

from typing import List, Dict, Any, Tuple
import re

class ScoringEngine:
    def __init__(
        self,
        weight_skills: float = 0.40,
        weight_tfidf: float = 0.30,
        weight_domain: float = 0.20,
        weight_education: float = 0.10
    ):
        # Ensure weights sum to 1.0
        total = weight_skills + weight_tfidf + weight_domain + weight_education
        self.w_skills = weight_skills / total
        self.w_tfidf = weight_tfidf / total
        self.w_domain = weight_domain / total
        self.w_education = weight_education / total

    @staticmethod
    def compute_skill_overlap(student_skills: List[str], required_skills: List[str]) -> Tuple[float, List[str], List[str]]:
        """
        Computes the percentage of required skills satisfied by the student,
        along with exact matched and missing skill lists.
        """
        if not required_skills:
            return 100.0, student_skills, []

        student_norm = {s.strip().lower(): s for s in student_skills}
        matched = []
        missing = []

        for req in required_skills:
            clean_req = req.strip()
            if clean_req.lower() in student_norm:
                matched.append(student_norm[clean_req.lower()])
            else:
                missing.append(clean_req)

        coverage_ratio = len(matched) / len(required_skills)
        coverage_score = round(coverage_ratio * 100.0, 2)
        return coverage_score, matched, missing

    @staticmethod
    def compute_domain_alignment(target_domain: str, internship_domain: str) -> float:
        """
        Calculates semantic match between student's career interest/domain and the internship domain.
        """
        if not target_domain or not internship_domain:
            return 50.0  # Neutral baseline

        target_clean = target_domain.lower()
        domain_clean = internship_domain.lower()

        # Exact match or substring
        if target_clean == domain_clean:
            return 100.0
        if target_clean in domain_clean or domain_clean in target_clean:
            return 85.0

        # Keyword overlap
        words_target = set(re.findall(r'\w+', target_clean))
        words_domain = set(re.findall(r'\w+', domain_clean))
        overlap = words_target.intersection(words_domain)
        if overlap:
            return 75.0

        return 35.0  # Minimal alignment

    @staticmethod
    def compute_education_compatibility(department: str, degree: str, domain: str) -> float:
        """
        Assesses relevance of student's academic degree & major to the internship domain.
        """
        dept_str = f"{department} {degree}".lower()
        dom_str = domain.lower()

        # Tech/Engineering match
        tech_keywords = ['computer', 'software', 'data', 'information', 'ai', 'robotics', 'engineering', 'technology', 'b.tech', 'bca', 'mca']
        student_is_tech = any(k in dept_str for k in tech_keywords)

        if student_is_tech:
            return 100.0
        return 60.0

    def calculate_score(
        self,
        student_skills: List[str],
        student_profile: Dict[str, Any],
        internship: Dict[str, Any],
        tfidf_similarity: float
    ) -> Dict[str, Any]:
        """
        Calculates the weighted final recommendation score and generates an explanation.
        """
        req_skills = internship.get('required_skills', [])
        if isinstance(req_skills, str):
            req_skills = [s.strip() for s in req_skills.split(',') if s.strip()]

        # 1. Skill coverage score (0-100)
        skill_coverage, matched, missing = self.compute_skill_overlap(student_skills, req_skills)

        # 2. TF-IDF similarity (0-100)
        tfidf_score = round(float(tfidf_similarity) * 100.0, 2)

        # 3. Domain alignment (0-100)
        target_domain = student_profile.get('preferred_domain') or student_profile.get('target_role') or ""
        internship_domain = internship.get('domain', '')
        domain_score = self.compute_domain_alignment(target_domain, internship_domain)

        # 4. Education compatibility (0-100)
        dept = student_profile.get('department') or student_profile.get('major') or ""
        degree = student_profile.get('degree', '')
        edu_score = self.compute_education_compatibility(dept, degree, internship_domain)

        # Weighted calculation
        final_score = (
            (skill_coverage * self.w_skills) +
            (tfidf_score * self.w_tfidf) +
            (domain_score * self.w_domain) +
            (edu_score * self.w_education)
        )
        final_score = round(float(min(max(final_score, 0.0), 100.0)), 1)

        # Construct explanation
        explanation = (
            f"Overall Match: {final_score}%. "
            f"You possess {len(matched)} of {len(req_skills)} required technical skills ({skill_coverage}% coverage). "
            f"Content similarity via TF-IDF vector analysis is {tfidf_score}%. "
            f"Domain affinity ({internship_domain}) is rated at {domain_score}%, and education relevance is {edu_score}%."
        )

        return {
            'final_match_score': final_score,
            'tfidf_similarity': round(float(tfidf_similarity), 4),
            'skill_coverage_percentage': skill_coverage,
            'domain_alignment_score': domain_score,
            'education_compatibility_score': edu_score,
            'matched_skills': matched,
            'missing_skills': missing,
            'explanation': explanation
        }
