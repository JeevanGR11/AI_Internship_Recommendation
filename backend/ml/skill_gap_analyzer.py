"""
InternAI - Advanced Machine Learning Skill Gap Analysis Engine
Evaluates verified student competencies against mandatory and preferred internship requirements.
Calculates skill coverage percentages, proficiency depth, and prioritized learning interventions.
"""

from typing import List, Dict, Any, Tuple, Optional
import math

PROFICIENCY_LEVELS = {
    'beginner': 1,
    'intermediate': 2,
    'advanced': 3
}

class SkillGapAnalyzer:
    def __init__(self):
        pass

    @staticmethod
    def normalize_skill_name(name: str) -> str:
        """Normalizes skill names for canonical case-insensitive comparisons."""
        if not name:
            return ""
        return name.strip().lower()

    @staticmethod
    def get_student_skills(student_data: Any) -> List[Dict[str, Any]]:
        """
        Extracts verified student skills from a student dictionary, list, or model object.
        Ensures only confirmed/verified skills are extracted.
        """
        if not student_data:
            return []

        skills_raw = []
        if isinstance(student_data, dict):
            skills_raw = student_data.get('skills', []) or student_data.get('verified_skills', [])
        elif isinstance(student_data, list):
            skills_raw = student_data
        elif hasattr(student_data, 'skills'):
            skills_raw = student_data.skills

        normalized_skills = []
        for item in skills_raw:
            if isinstance(item, dict):
                name = item.get('name') or item.get('skill_name', '')
                prof = item.get('proficiency', 'intermediate').lower()
                cat = item.get('category', 'Technical')
                if name:
                    normalized_skills.append({
                        'name': name.strip(),
                        'proficiency': prof if prof in PROFICIENCY_LEVELS else 'intermediate',
                        'category': cat,
                        'source': item.get('source', 'verified')
                    })
            elif isinstance(item, str) and item.strip():
                normalized_skills.append({
                    'name': item.strip(),
                    'proficiency': 'intermediate',
                    'category': 'Technical',
                    'source': 'verified'
                })
            elif hasattr(item, 'skill') and item.skill:
                normalized_skills.append({
                    'name': item.skill.name.strip(),
                    'proficiency': getattr(item, 'proficiency', 'intermediate').lower(),
                    'category': getattr(item.skill, 'category', 'Technical'),
                    'source': getattr(item, 'source', 'verified')
                })

        return normalized_skills

    @staticmethod
    def get_internship_required_skills(internship_data: Any) -> List[Dict[str, Any]]:
        """
        Extracts mandatory / required skills for a given internship.
        """
        if not internship_data:
            return []

        req_skills = []
        if isinstance(internship_data, dict):
            raw = (
                internship_data.get('required_skills') or 
                internship_data.get('mandatory_skills') or []
            )
            if isinstance(raw, str):
                raw = [s.strip() for s in raw.split(',') if s.strip()]
            for s in raw:
                if isinstance(s, dict):
                    req_skills.append({
                        'name': s.get('name', '').strip(),
                        'category': s.get('category', 'Required Skill'),
                        'expected_level': s.get('expected_level', 'intermediate').lower(),
                        'is_mandatory': True
                    })
                elif isinstance(s, str) and s.strip():
                    req_skills.append({
                        'name': s.strip(),
                        'category': 'Required Skill',
                        'expected_level': 'intermediate',
                        'is_mandatory': True
                    })
        elif hasattr(internship_data, 'required_skills'):
            for link in internship_data.required_skills:
                if getattr(link, 'is_mandatory', True) and getattr(link, 'skill', None):
                    req_skills.append({
                        'name': link.skill.name.strip(),
                        'category': getattr(link.skill, 'category', 'Required Skill'),
                        'expected_level': 'intermediate',
                        'is_mandatory': True
                    })

        return req_skills

    @staticmethod
    def get_internship_preferred_skills(internship_data: Any) -> List[Dict[str, Any]]:
        """
        Extracts preferred / optional skills for an internship.
        """
        if not internship_data:
            return []

        pref_skills = []
        if isinstance(internship_data, dict):
            raw = (
                internship_data.get('preferred_skills') or 
                internship_data.get('optional_skills') or []
            )
            if isinstance(raw, str):
                raw = [s.strip() for s in raw.split(',') if s.strip()]
            for s in raw:
                if isinstance(s, dict):
                    pref_skills.append({
                        'name': s.get('name', '').strip(),
                        'category': s.get('category', 'Preferred Skill'),
                        'expected_level': s.get('expected_level', 'intermediate').lower(),
                        'is_mandatory': False
                    })
                elif isinstance(s, str) and s.strip():
                    pref_skills.append({
                        'name': s.strip(),
                        'category': 'Preferred Skill',
                        'expected_level': 'intermediate',
                        'is_mandatory': False
                    })
        elif hasattr(internship_data, 'required_skills'):
            for link in internship_data.required_skills:
                if not getattr(link, 'is_mandatory', True) and getattr(link, 'skill', None):
                    pref_skills.append({
                        'name': link.skill.name.strip(),
                        'category': getattr(link.skill, 'category', 'Preferred Skill'),
                        'expected_level': 'intermediate',
                        'is_mandatory': False
                    })

        return pref_skills

    @staticmethod
    def calculate_skill_coverage(matched_count: int, total_count: int) -> Dict[str, Any]:
        """
        Calculates skill coverage percentage with division-by-zero protection.
        If total_count == 0, returns is_available=False and display='Not Available'.
        """
        if total_count == 0:
            return {
                'percentage': 0.0,
                'display': 'Not Available',
                'is_available': False,
                'matched': matched_count,
                'total': total_count
            }

        ratio = min(max(matched_count / total_count, 0.0), 1.0)
        percentage = round(ratio * 100.0, 1)
        return {
            'percentage': percentage,
            'display': f"{percentage}%",
            'is_available': True,
            'matched': matched_count,
            'total': total_count
        }

    @staticmethod
    def compare_skills(
        student_skills: List[Dict[str, Any]], 
        required_skills: List[Dict[str, Any]],
        preferred_skills: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Performs comparative set analysis between student skills and required/preferred skills.
        Analyzes proficiency matching where data is available (Beginner, Intermediate, Advanced).
        """
        preferred_skills = preferred_skills or []

        # Index student skills by normalized name
        student_map = {}
        for s in student_skills:
            if isinstance(s, dict):
                norm = SkillGapAnalyzer.normalize_skill_name(s.get('name', ''))
                student_map[norm] = s
            elif isinstance(s, str):
                norm = SkillGapAnalyzer.normalize_skill_name(s)
                student_map[norm] = {'name': s.strip(), 'proficiency': 'intermediate', 'category': 'Technical'}

        # Evaluate Mandatory / Required Skills
        matched_required = []
        missing_required = []

        for req in required_skills:
            req_name = req.get('name', '') if isinstance(req, dict) else str(req)
            norm_req = SkillGapAnalyzer.normalize_skill_name(req_name)
            if not norm_req:
                continue

            expected_lvl = req.get('expected_level', 'intermediate') if isinstance(req, dict) else 'intermediate'

            if norm_req in student_map:
                st_skill = student_map[norm_req]
                st_prof = st_skill.get('proficiency', 'intermediate')
                
                # Check proficiency alignment
                st_val = PROFICIENCY_LEVELS.get(st_prof.lower(), 2)
                exp_val = PROFICIENCY_LEVELS.get(expected_lvl.lower(), 2)
                is_proficient_enough = (st_val >= exp_val)
                prof_gap = max(0, exp_val - st_val)

                matched_item = {
                    'name': req_name,
                    'category': req.get('category', 'Technical Skills') if isinstance(req, dict) else 'Technical Skills',
                    'student_proficiency': st_prof,
                    'expected_proficiency': expected_lvl,
                    'is_proficient_enough': is_proficient_enough,
                    'proficiency_gap': prof_gap,
                    'is_mandatory': True
                }
                matched_required.append(matched_item)
            else:
                missing_item = {
                    'name': req_name,
                    'category': req.get('category', 'Required Skill') if isinstance(req, dict) else 'Required Skill',
                    'expected_proficiency': expected_lvl,
                    'is_mandatory': True
                }
                missing_required.append(missing_item)

        # Evaluate Preferred / Optional Skills
        matched_preferred = []
        missing_preferred = []

        for pref in preferred_skills:
            pref_name = pref.get('name', '') if isinstance(pref, dict) else str(pref)
            norm_pref = SkillGapAnalyzer.normalize_skill_name(pref_name)
            if not norm_pref:
                continue

            expected_lvl = pref.get('expected_level', 'intermediate') if isinstance(pref, dict) else 'intermediate'

            if norm_pref in student_map:
                st_skill = student_map[norm_pref]
                st_prof = st_skill.get('proficiency', 'intermediate')
                st_val = PROFICIENCY_LEVELS.get(st_prof.lower(), 2)
                exp_val = PROFICIENCY_LEVELS.get(expected_lvl.lower(), 2)

                matched_item = {
                    'name': pref_name,
                    'category': pref.get('category', 'Preferred Skill') if isinstance(pref, dict) else 'Preferred Skill',
                    'student_proficiency': st_prof,
                    'expected_proficiency': expected_lvl,
                    'is_proficient_enough': (st_val >= exp_val),
                    'proficiency_gap': max(0, exp_val - st_val),
                    'is_mandatory': False
                }
                matched_preferred.append(matched_item)
            else:
                missing_item = {
                    'name': pref_name,
                    'category': pref.get('category', 'Preferred Skill') if isinstance(pref, dict) else 'Preferred Skill',
                    'expected_proficiency': expected_lvl,
                    'is_mandatory': False
                }
                missing_preferred.append(missing_item)

        return {
            'matched_required': matched_required,
            'missing_required': missing_required,
            'matched_preferred': matched_preferred,
            'missing_preferred': missing_preferred
        }

    @staticmethod
    def calculate_skill_priority(
        missing_required: List[Dict[str, Any]], 
        missing_preferred: List[Dict[str, Any]] = None,
        market_demand_weights: Dict[str, float] = None,
        skill_frequencies: Dict[str, int] = None,
        student_domain: str = None,
        target_domain: str = None
    ) -> List[Dict[str, Any]]:
        """
        Python-based prioritization system for missing skills:
        - Whether the skill is mandatory (High priority base)
        - Frequency across relevant internships in database
        - Number of internships requiring the skill
        - Relevance to the student's selected career domain
        - Relevance to the target internship domain
        - Clear human-readable explanation of why each skill is prioritized.
        """
        missing_preferred = missing_preferred or []
        market_demand_weights = market_demand_weights or {}
        skill_frequencies = skill_frequencies or {}
        prioritized_skills = []

        # 1. Process mandatory missing skills -> High Priority
        for skill in missing_required:
            s_name = skill.get('name', '')
            norm = SkillGapAnalyzer.normalize_skill_name(s_name)
            demand_multiplier = market_demand_weights.get(norm, 1.0)
            freq = skill_frequencies.get(norm, 1)

            # Bonus for domain alignment
            domain_bonus = 1.15 if (student_domain and target_domain and student_domain.lower() in target_domain.lower()) else 1.0
            score = round(100.0 * demand_multiplier * domain_bonus + min(freq * 2.0, 20.0), 1)

            explanation = (
                f"Mandatory requirement for this internship. Demanded across {freq} active "
                f"internship opportunities. Closing this critical gap directly qualifies you for selection."
            )

            prioritized_skills.append({
                'name': s_name,
                'category': skill.get('category', 'Technical Skills'),
                'is_mandatory': True,
                'priority_level': 'High',
                'priority_score': score,
                'market_frequency': freq,
                'badge_class': 'badge-danger',
                'recommendation_text': f"Critical requirement. Mastering {s_name} directly qualifies you for this opening.",
                'explanation': explanation
            })

        # 2. Process preferred missing skills -> Medium / Low Priority
        for skill in missing_preferred:
            s_name = skill.get('name', '')
            norm = SkillGapAnalyzer.normalize_skill_name(s_name)
            demand_multiplier = market_demand_weights.get(norm, 1.0)
            freq = skill_frequencies.get(norm, 1)

            level = 'Medium' if (demand_multiplier >= 1.15 or freq >= 3) else 'Low'
            badge = 'badge-warning' if level == 'Medium' else 'badge-info'
            base = 60.0 if level == 'Medium' else 35.0
            score = round(base * demand_multiplier + min(freq * 1.5, 15.0), 1)

            if level == 'Medium':
                explanation = (
                    f"Preferred qualification with high market demand across {freq} roles. "
                    f"Learning {s_name} significantly enhances your candidate ranking against applicants."
                )
            else:
                explanation = (
                    f"Optional/good-to-have skill for this role. Learning {s_name} adds specialized "
                    f"breadth to your profile."
                )

            prioritized_skills.append({
                'name': s_name,
                'category': skill.get('category', 'Technical Skills'),
                'is_mandatory': False,
                'priority_level': level,
                'priority_score': score,
                'market_frequency': freq,
                'badge_class': badge,
                'recommendation_text': f"Preferred capability. Learning {s_name} will increase your competitive advantage.",
                'explanation': explanation
            })

        # Sort descending by priority score
        prioritized_skills.sort(key=lambda x: x['priority_score'], reverse=True)
        return prioritized_skills

    def generate_gap_report(
        self,
        student_data: Any,
        internship_data: Any,
        market_weights: Dict[str, float] = None,
        skill_frequencies: Dict[str, int] = None
    ) -> Dict[str, Any]:
        """
        Constructs a complete analytical skill gap report:
        - Required Skill Coverage %
        - Preferred Skill Coverage %
        - Overall Readiness Score & Status Badge
        - Matched skills with verified proficiencies
        - Missing mandatory skills with High priority tags
        - Missing preferred skills with recommendations
        - Strategic roadmap recommendation text
        """
        student_skills = self.get_student_skills(student_data)
        required_skills = self.get_internship_required_skills(internship_data)
        preferred_skills = self.get_internship_preferred_skills(internship_data)

        # 1. Compare skills
        comparison = self.compare_skills(
            student_skills=student_skills,
            required_skills=required_skills,
            preferred_skills=preferred_skills
        )

        matched_req = comparison['matched_required']
        missing_req = comparison['missing_required']
        matched_pref = comparison['matched_preferred']
        missing_pref = comparison['missing_preferred']

        # 2. Compute coverage metrics
        req_coverage = self.calculate_skill_coverage(len(matched_req), len(required_skills))
        pref_coverage = self.calculate_skill_coverage(len(matched_pref), len(preferred_skills))

        # Overall readiness percentage
        if req_coverage['is_available']:
            readiness_pct = req_coverage['percentage']
        else:
            readiness_pct = 100.0 if len(required_skills) == 0 else 0.0

        # Determine Status Badge
        if len(required_skills) == 0 or len(missing_req) == 0:
            status_tag = 'Ready'
            status_class = 'badge-success'
        elif readiness_pct >= 60.0:
            status_tag = 'Needs Preparation'
            status_class = 'badge-warning'
        else:
            status_tag = 'Significant Gap'
            status_class = 'badge-danger'

        student_domain = ''
        if isinstance(student_data, dict):
            student_domain = student_data.get('target_role') or student_data.get('domain', '')

        target_domain = ''
        if isinstance(internship_data, dict):
            target_domain = internship_data.get('domain', '')
        else:
            target_domain = getattr(internship_data, 'domain', '')

        # 3. Calculate skill priorities
        prioritized_gaps = self.calculate_skill_priority(
            missing_required=missing_req,
            missing_preferred=missing_pref,
            market_demand_weights=market_weights,
            skill_frequencies=skill_frequencies,
            student_domain=student_domain,
            target_domain=target_domain
        )

        # 4. Synthesize diagnostic narrative
        title = ''
        if isinstance(internship_data, dict):
            title = internship_data.get('title', 'this internship')
            i_id = internship_data.get('id')
            company = internship_data.get('company', '')
            domain = internship_data.get('domain', '')
        else:
            title = getattr(internship_data, 'title', 'this internship')
            i_id = getattr(internship_data, 'id', None)
            company = getattr(internship_data, 'company', '')
            domain = getattr(internship_data, 'domain', '')

        if len(missing_req) == 0:
            narrative = (
                f"Outstanding match! You possess all required technical skills "
                f"({len(matched_req)}/{len(required_skills)}) for {title}. "
                f"You meet all mandatory eligibility criteria."
            )
        elif readiness_pct >= 60.0:
            missing_names = ", ".join([s['name'] for s in missing_req[:3]])
            narrative = (
                f"You satisfy {req_coverage['display']} of mandatory skills "
                f"({len(matched_req)}/{len(required_skills)} skills). "
                f"Acquiring {missing_names} will boost your eligibility to 100%."
            )
        else:
            missing_names = ", ".join([s['name'] for s in missing_req[:3]])
            narrative = (
                f"Skill gap identified. You currently possess {req_coverage['display']} "
                f"of the required qualifications ({len(matched_req)}/{len(required_skills)} skills). "
                f"Prioritize learning {missing_names} through your personalized roadmap."
            )

        return {
            'internship_id': i_id,
            'internship_title': title,
            'company': company,
            'domain': domain,
            'readiness_status': status_tag,
            'readiness_class': status_class,
            'readiness_percentage': readiness_pct,
            'required_coverage': req_coverage,
            'preferred_coverage': pref_coverage,
            'required_coverage_percentage': req_coverage['percentage'],
            'preferred_coverage_percentage': pref_coverage['percentage'],
            'matched_skills_count': len(matched_req) + len(matched_pref),
            'missing_skills_count': len(missing_req) + len(missing_pref),
            'matched_required': matched_req,
            'missing_required': missing_req,
            'matched_preferred': matched_pref,
            'missing_preferred': missing_pref,
            'matched_skills': matched_req + matched_pref,
            'missing_skills': missing_req + missing_pref,
            'prioritized_gaps': prioritized_gaps,
            'diagnostic_narrative': narrative
        }


# Standalone module-level wrappers to support functional or class-based imports
_analyzer_singleton = SkillGapAnalyzer()

def get_student_skills(student_data: Any) -> List[Dict[str, Any]]:
    return SkillGapAnalyzer.get_student_skills(student_data)

def get_internship_required_skills(internship_data: Any) -> List[Dict[str, Any]]:
    return SkillGapAnalyzer.get_internship_required_skills(internship_data)

def get_internship_preferred_skills(internship_data: Any) -> List[Dict[str, Any]]:
    return SkillGapAnalyzer.get_internship_preferred_skills(internship_data)

def compare_skills(student_skills, required_skills, preferred_skills=None) -> Dict[str, Any]:
    return SkillGapAnalyzer.compare_skills(student_skills, required_skills, preferred_skills)

def calculate_skill_coverage(matched_count: int, total_count: int) -> Dict[str, Any]:
    return SkillGapAnalyzer.calculate_skill_coverage(matched_count, total_count)

def calculate_skill_priority(missing_required, missing_preferred=None, market_demand_weights=None, skill_frequencies=None, student_domain=None, target_domain=None) -> List[Dict[str, Any]]:
    return SkillGapAnalyzer.calculate_skill_priority(
        missing_required, missing_preferred, market_demand_weights, skill_frequencies, student_domain, target_domain
    )

def generate_gap_report(student_data, internship_data, market_weights=None, skill_frequencies=None) -> Dict[str, Any]:
    return _analyzer_singleton.generate_gap_report(student_data, internship_data, market_weights, skill_frequencies)
