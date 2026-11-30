"""
InternAI - Advanced NLP Skill Extraction Engine
Tokenizes, normalizes, and extracts multi-word and single-word technical competencies from resume text.
Integrates NLTK, regular expressions, and curated technical taxonomy.
"""

import re
from typing import List, Dict, Set, Any
import nltk
from .skills_dictionary import (
    SKILLS_DICTIONARY, 
    SKILL_ALIASES, 
    get_skill_category, 
    get_all_canonical_skills
)

class SkillExtractor:
    def __init__(self, skills_catalog: List[str] = None):
        """
        Initializes the skill extraction engine.
        Accepts optional external database skills catalog to augment canonical dictionary.
        """
        # Canonical skills set
        self.canonical_skills = set(get_all_canonical_skills())
        if skills_catalog:
            for s in skills_catalog:
                if s and len(s.strip()) > 0:
                    self.canonical_skills.add(s.strip())

        # Compile specialized regex patterns for edge-case languages
        self.special_patterns = {
            'C++': re.compile(r'(?:(?<![a-zA-Z0-9])C\+\+(?![a-zA-Z0-9+])|\bcpp\b)', re.IGNORECASE),
            'C#': re.compile(r'(?:(?<![a-zA-Z0-9])C#(?![a-zA-Z0-9#])|\bc-sharp\b)', re.IGNORECASE),
            'C': re.compile(r'(?:\bC\b(?:\s+(?:programming|language))?|\bC\s*[\/,]\s*C\+\+)', re.ASCII),
            'R': re.compile(r'(?:\bR\b(?:\s+(?:programming|language|studio))?|\bR\s*[\/,]\s*Python)', re.ASCII),
            '.NET': re.compile(r'(?<![a-zA-Z0-9])\.NET(?![a-zA-Z0-9])', re.IGNORECASE),
            'Node.js': re.compile(r'(?:\bNode\.js\b|\bNodejs\b|\bNode\s+js\b)', re.IGNORECASE),
            'React.js': re.compile(r'(?:\bReact\.js\b|\bReactjs\b|\bReact\s+js\b)', re.IGNORECASE),
            'Vue.js': re.compile(r'(?:\bVue\.js\b|\bVuejs\b|\bVue\s+js\b)', re.IGNORECASE),
            'Next.js': re.compile(r'(?:\bNext\.js\b|\bNextjs\b|\bNext\s+js\b)', re.IGNORECASE),
            'Express.js': re.compile(r'(?:\bExpress\.js\b|\bExpressjs\b|\bExpress\s+js\b)', re.IGNORECASE),
            'REST API': re.compile(r'(?:\bREST(?:ful)?\s*API[s]?\b)', re.IGNORECASE)
        }

    def preprocess_text(self, text: str) -> str:
        """
        Cleans and normalizes text for token matching.
        """
        if not text:
            return ""
        # Replace non-standard whitespace and tabs
        normalized = text.replace('\xa0', ' ').replace('\t', ' ')
        return normalized

    def extract_skills_from_text(self, text: str) -> List[str]:
        """
        Extracts a clean, deduplicated, sorted list of canonical skill names found in the text.
        """
        detailed = self.extract_detailed_skills(text)
        return sorted([item['name'] for item in detailed['skills']])

    def extract_detailed_skills(self, text: str) -> Dict[str, Any]:
        """
        Performs full NLP skill analysis:
        Returns list of skills, category breakdown, frequency count, and match confidence.
        """
        if not text:
            return {'skills': [], 'categories': {}, 'total_detected': 0}

        cleaned = self.preprocess_text(text)
        detected_skills = {}  # canonical_name -> { 'count': int, 'category': str }

        # 1. Match specialized regex patterns first
        for skill_name, pattern in self.special_patterns.items():
            matches = pattern.findall(cleaned)
            if matches:
                canonical = SKILL_ALIASES.get(skill_name.lower(), skill_name)
                count = len(matches)
                detected_skills[canonical] = {
                    'count': count,
                    'category': get_skill_category(canonical)
                }

        # 2. Match multi-word phrase skills (e.g. "Machine Learning", "Scikit-Learn")
        lower_text = cleaned.lower()
        for skill in self.canonical_skills:
            if ' ' in skill or '-' in skill:
                skill_lower = skill.lower()
                pattern = r'\b' + re.escape(skill_lower) + r'\b'
                matches = re.findall(pattern, lower_text)
                if matches:
                    canonical = SKILL_ALIASES.get(skill_lower, skill)
                    if canonical not in detected_skills:
                        detected_skills[canonical] = {
                            'count': len(matches),
                            'category': get_skill_category(canonical)
                        }

        # 3. Match alias mappings (e.g. "sklearn" -> "Scikit-Learn", "postgres" -> "PostgreSQL")
        for alias, canonical in SKILL_ALIASES.items():
            pattern = r'\b' + re.escape(alias) + r'\b'
            matches = re.findall(pattern, lower_text)
            if matches:
                if canonical not in detected_skills:
                    detected_skills[canonical] = {
                        'count': len(matches),
                        'category': get_skill_category(canonical)
                    }
                else:
                    detected_skills[canonical]['count'] += len(matches)

        # 4. Standard single-word skills matching via word boundary regex
        for skill in self.canonical_skills:
            # Skip single-letter skills handled by special patterns (C, R)
            if len(skill) <= 1 or skill in self.special_patterns:
                continue

            if ' ' not in skill and '-' not in skill:
                pattern = r'\b' + re.escape(skill) + r'\b'
                matches = re.findall(pattern, cleaned, re.IGNORECASE)
                if matches:
                    canonical = SKILL_ALIASES.get(skill.lower(), skill)
                    if canonical not in detected_skills:
                        detected_skills[canonical] = {
                            'count': len(matches),
                            'category': get_skill_category(canonical)
                        }
                    else:
                        detected_skills[canonical]['count'] += len(matches)

        # Format output
        skills_output = []
        categories_output = {}

        for name, data in detected_skills.items():
            category = data['category']
            item = {
                'name': name,
                'category': category,
                'mentions': data['count']
            }
            skills_output.append(item)

            if category not in categories_output:
                categories_output[category] = []
            categories_output[category].append(name)

        # Sort by mentions desc, then alphabetically
        skills_output.sort(key=lambda x: (-x['mentions'], x['name']))

        return {
            'skills': skills_output,
            'categories': categories_output,
            'total_detected': len(skills_output)
        }
