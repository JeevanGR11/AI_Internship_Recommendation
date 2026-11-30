"""
InternAI - Internship Ranker & Multi-Criteria Filtering Engine
Filters, sorts, and ranks recommended internships by match percentage.
"""

from typing import List, Dict, Any

class InternshipRanker:
    @staticmethod
    def filter_and_rank(
        scored_internships: List[Dict[str, Any]],
        search_query: str = None,
        domain_filter: str = None,
        location_filter: str = None,
        type_filter: str = None,
        min_score: float = 0.0,
        sort_by: str = 'score_desc'
    ) -> List[Dict[str, Any]]:
        """
        Applies multi-criteria search, domain, location, and type filters,
        then ranks internships by match score.
        """
        results = []

        for item in scored_internships:
            internship = item.get('internship', {})
            score = item.get('final_match_score', 0.0)

            # Minimum score threshold
            if score < min_score:
                continue

            # Active status check
            if not internship.get('is_active', True):
                continue

            # Domain filter
            if domain_filter and domain_filter.lower() != 'all':
                item_domain = internship.get('domain', '').lower()
                if domain_filter.lower() not in item_domain:
                    continue

            # Location filter
            if location_filter and location_filter.lower() != 'all':
                item_loc = internship.get('location', '').lower()
                if location_filter.lower() not in item_loc:
                    continue

            # Internship Type filter (Remote, Hybrid, Full-time, Part-time)
            if type_filter and type_filter.lower() != 'all':
                item_type = internship.get('internship_type', '').lower()
                if type_filter.lower() not in item_type:
                    continue

            # Text Search Query
            if search_query:
                q = search_query.lower()
                title = internship.get('title', '').lower()
                company = internship.get('company', '').lower()
                desc = internship.get('description', '').lower()
                req_skills = " ".join(internship.get('required_skills', [])).lower()

                if q not in title and q not in company and q not in desc and q not in req_skills:
                    continue

            results.append(item)

        # Sort results
        if sort_by == 'score_desc':
            results.sort(key=lambda x: x.get('final_match_score', 0.0), reverse=True)
        elif sort_by == 'score_asc':
            results.sort(key=lambda x: x.get('final_match_score', 0.0))
        elif sort_by == 'title_asc':
            results.sort(key=lambda x: x.get('internship', {}).get('title', ''))

        return results
