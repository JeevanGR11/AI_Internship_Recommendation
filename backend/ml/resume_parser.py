"""
InternAI - Advanced Resume Parser Module
Extracts and normalizes textual content from multi-page PDF resumes using pdfplumber.
"""

import os
import re
from typing import Dict, Any, List
import pdfplumber

class ResumeParser:
    def __init__(self, file_path: str):
        self.file_path = file_path
        if not os.path.exists(self.file_path):
            raise FileNotFoundError(f"Resume file not found at: {self.file_path}")

    def clean_text(self, text: str) -> str:
        """
        Normalizes unicode characters, ligatures, bullet points, and excessive whitespace.
        """
        if not text:
            return ""

        # Replace non-breaking spaces and common unicode ligatures
        text = text.replace('\xa0', ' ').replace('\u2022', ' • ').replace('\t', ' ')
        
        # Replace multiple spaces with a single space
        text = re.sub(r'[ ]{2,}', ' ', text)
        
        # Normalize newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()

    def extract_text(self) -> str:
        """
        Extracts clean plain text across all document pages.
        """
        extracted_pages = []
        try:
            with pdfplumber.open(self.file_path) as pdf:
                for idx, page in enumerate(pdf.pages, start=1):
                    page_text = page.extract_text()
                    if page_text:
                        cleaned = self.clean_text(page_text)
                        if cleaned:
                            extracted_pages.append(cleaned)
        except Exception as e:
            raise RuntimeError(f"Error parsing PDF with pdfplumber: {str(e)}")

        return "\n\n".join(extracted_pages)

    def get_document_metadata(self) -> Dict[str, Any]:
        """
        Returns structural document stats (page count, char count, word count).
        """
        full_text = self.extract_text()
        words = full_text.split()
        
        page_count = 1
        try:
            with pdfplumber.open(self.file_path) as pdf:
                page_count = len(pdf.pages)
        except Exception:
            pass

        return {
            'page_count': page_count,
            'character_count': len(full_text),
            'word_count': len(words),
            'has_text': len(words) > 0
        }

    def extract_sections(self) -> Dict[str, str]:
        """
        Heuristically partitions resume into common sections:
        Education, Experience, Skills, Projects.
        """
        text = self.extract_text()
        sections = {
            'skills': '',
            'experience': '',
            'education': '',
            'projects': '',
            'full_text': text
        }

        # Common section heading patterns
        patterns = {
            'skills': re.compile(r'(?:skills|technical skills|technical competencies|core competencies|expertise)', re.IGNORECASE),
            'experience': re.compile(r'(?:experience|work experience|employment history|work history|professional experience)', re.IGNORECASE),
            'education': re.compile(r'(?:education|academic background|qualifications|academic credentials)', re.IGNORECASE),
            'projects': re.compile(r'(?:projects|academic projects|personal projects|key projects)', re.IGNORECASE)
        }

        # Split text into lines
        lines = text.split('\n')
        current_section = None
        section_buffers = {k: [] for k in sections}

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            matched_sec = None
            for sec_name, pattern in patterns.items():
                if pattern.fullmatch(line_stripped) or (len(line_stripped) < 35 and pattern.search(line_stripped)):
                    matched_sec = sec_name
                    break

            if matched_sec:
                current_section = matched_sec
            elif current_section:
                section_buffers[current_section].append(line_stripped)

        for sec_name, lines_arr in section_buffers.items():
            if sec_name != 'full_text':
                sections[sec_name] = "\n".join(lines_arr)

        return sections
