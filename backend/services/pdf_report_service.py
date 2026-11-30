"""
InternAI - PDF Report Generation Service
Generates publication-quality PDF documents using ReportLab for:
A. Student Performance Report
B. Internship Recommendation Report
C. Skill Gap Analysis Report
D. Learning Roadmap Report
E. Platform Analytics Executive Report
Adheres strictly to the InternAI royal-blue design language with structured tables,
metadata headers, and automated page numbering.
"""

import io
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

from models import (
    db, User, StudentProfile, Skill, StudentSkill,
    Internship, InternshipSkill, Recommendation,
    SkillGapAnalysis, LearningRoadmap, RoadmapModule
)


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas to dynamically compute and stamp 'Page X of Y' on document footers."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748b"))

        # Footer divider line
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.75)
        self.line(40, 40, letter[0] - 40, 40)

        # Left footer: Brand & Timestamp
        now_str = datetime.now(timezone.utc).strftime("%B %d, %Y - %H:%M UTC")
        self.drawString(40, 26, f"InternAI - AI Internship Recommendation & Skill Gap Analysis System | Generated {now_str}")

        # Right footer: Page count
        page_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(letter[0] - 40, 26, page_text)
        self.restoreState()


class PDFReportService:

    def __init__(self):
        self.palette = {
            'primary': colors.HexColor('#1d4ed8'),      # Royal Blue
            'primary_dark': colors.HexColor('#1e3a8a'), # Deep Navy
            'primary_light': colors.HexColor('#eff6ff'),# Soft Blue
            'secondary': colors.HexColor('#0f172a'),    # Dark Slate
            'text_dark': colors.HexColor('#1e293b'),    # Charcoal
            'text_muted': colors.HexColor('#64748b'),   # Muted Slate
            'border': colors.HexColor('#e2e8f0'),       # Border Gray
            'bg_light': colors.HexColor('#f8fafc'),     # Light Gray
            'success': colors.HexColor('#15803d'),      # Forest Green
            'warning': colors.HexColor('#b45309'),      # Amber
            'danger': colors.HexColor('#b91c1c')        # Red
        }

    def _get_styles(self):
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=self.palette['primary']
        )

        subtitle_style = ParagraphStyle(
            'DocSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=self.palette['text_muted']
        )

        h2_style = ParagraphStyle(
            'SectionH2',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=17,
            textColor=self.palette['secondary'],
            spaceBefore=14,
            spaceAfter=6
        )

        body_style = ParagraphStyle(
            'BodyTextCustom',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9.5,
            leading=13.5,
            textColor=self.palette['text_dark']
        )

        bold_style = ParagraphStyle(
            'BoldTextCustom',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        table_header = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=11,
            textColor=colors.white
        )

        table_cell = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11.5,
            textColor=self.palette['text_dark']
        )

        badge_success = ParagraphStyle(
            'BadgeSuccess',
            parent=table_cell,
            fontName='Helvetica-Bold',
            textColor=self.palette['success']
        )

        badge_danger = ParagraphStyle(
            'BadgeDanger',
            parent=table_cell,
            fontName='Helvetica-Bold',
            textColor=self.palette['danger']
        )

        return {
            'title': title_style,
            'subtitle': subtitle_style,
            'h2': h2_style,
            'body': body_style,
            'bold': bold_style,
            'table_header': table_header,
            'table_cell': table_cell,
            'badge_success': badge_success,
            'badge_danger': badge_danger
        }

    def _build_header(self, title: str, subtitle: str, styles) -> List[Any]:
        elements = []
        elements.append(Paragraph(f"<b>InternAI</b> &bull; {title}", styles['title']))
        elements.append(Paragraph(subtitle, styles['subtitle']))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=self.palette['primary'], spaceAfter=14))
        return elements

    # =========================================================================
    # A. Student Performance Report
    # =========================================================================
    def generate_student_performance_report(self, user_id: int) -> io.BytesIO:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=40,
            rightMargin=40,
            topMargin=40,
            bottomMargin=50
        )
        styles = self._get_styles()
        story = []

        # Header
        story.extend(self._build_header(
            "Student Academic & Skill Intelligence Report",
            f"Comprehensive technical competencies, AI clustering, and internship matching analytics for {user.full_name}",
            styles
        ))

        # 1. Academic & Personal Info Card
        profile = user.profile
        info_data = [
            [
                Paragraph("<b>Full Name:</b>", styles['bold']), Paragraph(user.full_name or "N/A", styles['body']),
                Paragraph("<b>Student Email:</b>", styles['bold']), Paragraph(user.email or "N/A", styles['body'])
            ],
            [
                Paragraph("<b>Institution:</b>", styles['bold']), Paragraph(user.college or "Institute of Technology", styles['body']),
                Paragraph("<b>Department:</b>", styles['bold']), Paragraph(f"{user.degree or 'B.Tech'} - {user.department or 'Computer Science'}", styles['body'])
            ],
            [
                Paragraph("<b>Target Role:</b>", styles['bold']), Paragraph(profile.target_role if profile and profile.target_role else "Machine Learning Engineer", styles['body']),
                Paragraph("<b>Skill Cluster:</b>", styles['bold']), Paragraph(profile.cluster_name if profile and profile.cluster_name else "Data Science & AI Specialist", styles['body'])
            ]
        ]
        t_info = Table(info_data, colWidths=[1.3*inch, 2.3*inch, 1.3*inch, 2.4*inch])
        t_info.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.palette['bg_light']),
            ('BOX', (0, 0), (-1, -1), 0.75, self.palette['border']),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t_info)
        story.append(Spacer(1, 14))

        # 2. Verified Technical Skills Table
        story.append(Paragraph("Verified Technical Competencies", styles['h2']))
        skills_header = [
            Paragraph("Skill Name", styles['table_header']),
            Paragraph("Category", styles['table_header']),
            Paragraph("Proficiency", styles['table_header']),
            Paragraph("Verification Source", styles['table_header'])
        ]
        skills_rows = [skills_header]
        for ss in user.skills:
            if ss.skill:
                skills_rows.append([
                    Paragraph(f"<b>{ss.skill.name}</b>", styles['table_cell']),
                    Paragraph(ss.skill.category or "Technical", styles['table_cell']),
                    Paragraph((ss.proficiency or "Intermediate").capitalize(), styles['table_cell']),
                    Paragraph((ss.source or "Verified").replace('_', ' ').capitalize(), styles['table_cell'])
                ])

        if len(skills_rows) == 1:
            skills_rows.append([Paragraph("No verified skills recorded yet.", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell'])])

        t_skills = Table(skills_rows, colWidths=[2.2*inch, 2.1*inch, 1.5*inch, 1.5*inch])
        t_skills.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary']),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_skills)
        story.append(Spacer(1, 14))

        # 3. Active Learning Roadmaps
        story.append(Paragraph("Active Learning Roadmaps & Progress", styles['h2']))
        roadmap_header = [
            Paragraph("Roadmap Title", styles['table_header']),
            Paragraph("Target Internship", styles['table_header']),
            Paragraph("Modules", styles['table_header']),
            Paragraph("Est. Duration", styles['table_header']),
            Paragraph("Progress", styles['table_header'])
        ]
        roadmap_rows = [roadmap_header]
        for rm in user.roadmaps:
            completed_mods = sum(1 for m in rm.modules if m.is_completed or m.status == 'Completed')
            roadmap_rows.append([
                Paragraph(f"<b>{rm.title}</b>", styles['table_cell']),
                Paragraph(rm.internship.title if rm.internship else (rm.target_role or "Role"), styles['table_cell']),
                Paragraph(f"{completed_mods} / {len(rm.modules)} Completed", styles['table_cell']),
                Paragraph(f"{rm.estimated_duration_weeks or len(rm.modules)} Weeks", styles['table_cell']),
                Paragraph(f"<b>{rm.completion_percentage}%</b>", styles['badge_success'] if rm.completion_percentage >= 50 else styles['table_cell'])
            ])

        if len(roadmap_rows) == 1:
            roadmap_rows.append([Paragraph("No active learning roadmaps enrolled.", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell'])])

        t_roadmaps = Table(roadmap_rows, colWidths=[2.2*inch, 2.0*inch, 1.2*inch, 1.0*inch, 0.9*inch])
        t_roadmaps.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary_dark']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_roadmaps)

        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer

    # =========================================================================
    # B. Internship Recommendation Report
    # =========================================================================
    def generate_recommendations_report(self, user_id: int) -> io.BytesIO:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=40,
            rightMargin=40,
            topMargin=40,
            bottomMargin=50
        )
        styles = self._get_styles()
        story = []

        story.extend(self._build_header(
            "Internship Recommendation Intelligence Report",
            f"Machine Learning match evaluations & compatibility rankings for {user.full_name} ({user.email})",
            styles
        ))

        verified_skills = set(ss.skill.name for ss in user.skills if ss.skill)
        recs = Recommendation.query.filter_by(user_id=user_id).order_by(Recommendation.match_score.desc()).all()

        story.append(Paragraph("Ranked Matching Opportunities", styles['h2']))

        table_header = [
            Paragraph("Rank", styles['table_header']),
            Paragraph("Opportunity & Company", styles['table_header']),
            Paragraph("Domain", styles['table_header']),
            Paragraph("Work Mode", styles['table_header']),
            Paragraph("Stipend", styles['table_header']),
            Paragraph("Match %", styles['table_header'])
        ]
        rows = [table_header]

        for idx, r in enumerate(recs, start=1):
            intern = r.internship
            if not intern:
                continue
            m_val = float(r.match_score) if r.match_score is not None else 0.0
            match_pct = round(m_val * 100, 1) if m_val <= 1.0 else round(m_val, 1)
            rows.append([
                Paragraph(f"<b>#{idx}</b>", styles['table_cell']),
                Paragraph(f"<b>{intern.title}</b><br/><font color='#64748b'>{intern.company}</font>", styles['table_cell']),
                Paragraph(intern.domain or "Software Dev", styles['table_cell']),
                Paragraph(f"{intern.internship_type or 'Remote'}<br/><font color='#64748b'>{intern.location or 'Flexible'}</font>", styles['table_cell']),
                Paragraph(intern.stipend or "Unpaid", styles['table_cell']),
                Paragraph(f"<b>{match_pct}%</b>", styles['badge_success'] if match_pct >= 70 else styles['table_cell'])
            ])

        if len(rows) == 1:
            rows.append([Paragraph("No recommendations generated yet. Please run recommendation engine.", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell'])])

        t_recs = Table(rows, colWidths=[0.5*inch, 2.5*inch, 1.4*inch, 1.3*inch, 0.9*inch, 0.7*inch])
        t_recs.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_recs)
        story.append(Spacer(1, 14))

        # Top 3 Detailed Explanations
        story.append(Paragraph("Top Matches Technical Breakdown", styles['h2']))
        for idx, r in enumerate(recs[:3], start=1):
            intern = r.internship
            if not intern:
                continue

            mandatory_skills = set(l.skill.name for l in intern.skills if l.skill and l.is_mandatory)
            preferred_skills = set(l.skill.name for l in intern.skills if l.skill and not l.is_mandatory)

            matched_req = list(mandatory_skills.intersection(verified_skills))
            missing_req = list(mandatory_skills.difference(verified_skills))

            matched_str = ", ".join(matched_req) if matched_req else "None yet"
            missing_str = ", ".join(missing_req) if missing_req else "All required skills acquired!"

            m_val = float(r.match_score) if r.match_score is not None else 0.0
            score_disp = round(m_val * 100, 1) if m_val <= 1.0 else round(m_val, 1)

            card_data = [
                [Paragraph(f"<b>#{idx}. {intern.title} &bull; {intern.company}</b> ({score_disp}% Match)", styles['bold'])],
                [Paragraph(f"<b>Matched Skills:</b> <font color='#15803d'>{matched_str}</font>", styles['body'])],
                [Paragraph(f"<b>Missing Skills to Acquire:</b> <font color='#b91c1c'>{missing_str}</font>", styles['body'])],
                [Paragraph(f"<b>AI Rationale:</b> <em>{r.explanation or 'Strong alignment with verified candidate profile.'}</em>", styles['body'])]
            ]
            t_card = Table(card_data, colWidths=[7.3*inch])
            t_card.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), self.palette['bg_light']),
                ('BOX', (0, 0), (-1, -1), 0.5, self.palette['border']),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(t_card)
            story.append(Spacer(1, 8))

        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer

    # =========================================================================
    # C. Skill Gap Analysis Report
    # =========================================================================
    def generate_skill_gap_report(self, user_id: int, internship_id: Optional[int] = None) -> io.BytesIO:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        # Resolve target internship / analysis
        analysis = None
        if internship_id:
            analysis = SkillGapAnalysis.query.filter_by(user_id=user_id, internship_id=internship_id).order_by(SkillGapAnalysis.analyzed_at.desc()).first()
        if not analysis:
            analysis = SkillGapAnalysis.query.filter_by(user_id=user_id).order_by(SkillGapAnalysis.analyzed_at.desc()).first()

        internship = analysis.internship if analysis else None
        if not internship and internship_id:
            internship = db.session.get(Internship, internship_id)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=40,
            rightMargin=40,
            topMargin=40,
            bottomMargin=50
        )
        styles = self._get_styles()
        story = []

        intern_title = internship.title if internship else "General Technical Benchmark"
        story.extend(self._build_header(
            "Skill Gap Analysis & Readiness Report",
            f"Competency deficit evaluation for target role: {intern_title}",
            styles
        ))

        # Target Overview
        target_company = internship.company if internship else "Industry Standard"
        coverage_pct = analysis.coverage_percentage if analysis else 65.0
        summary_data = [
            [
                Paragraph("<b>Candidate:</b>", styles['bold']), Paragraph(user.full_name, styles['body']),
                Paragraph("<b>Target Role:</b>", styles['bold']), Paragraph(intern_title, styles['body'])
            ],
            [
                Paragraph("<b>Company:</b>", styles['bold']), Paragraph(target_company, styles['body']),
                Paragraph("<b>Skill Coverage:</b>", styles['bold']), Paragraph(f"<b>{coverage_pct}% Ready</b>", styles['badge_success'] if coverage_pct >= 70 else styles['badge_danger'])
            ]
        ]
        t_sum = Table(summary_data, colWidths=[1.3*inch, 2.3*inch, 1.4*inch, 2.3*inch])
        t_sum.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.palette['bg_light']),
            ('BOX', (0, 0), (-1, -1), 0.75, self.palette['border']),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t_sum)
        story.append(Spacer(1, 14))

        # Required & Missing Skills Table
        story.append(Paragraph("Role Competency Matrix", styles['h2']))

        table_header = [
            Paragraph("Skill Name", styles['table_header']),
            Paragraph("Category", styles['table_header']),
            Paragraph("Requirement Type", styles['table_header']),
            Paragraph("Status", styles['table_header']),
            Paragraph("Recommended Priority", styles['table_header'])
        ]
        rows = [table_header]

        verified_skills = set(ss.skill.name for ss in user.skills if ss.skill)
        missing_skills_list = analysis.get_missing_skills() if analysis else []
        matched_skills_list = analysis.get_matched_skills() if analysis else []

        if internship:
            for link in internship.skills:
                sk = link.skill
                if not sk: continue
                is_possessed = sk.name in verified_skills or sk.name in matched_skills_list
                req_type = "Mandatory" if link.is_mandatory else "Preferred"
                status_p = Paragraph("<font color='#15803d'><b>Possessed</b></font>", styles['table_cell']) if is_possessed else Paragraph("<font color='#b91c1c'><b>Missing</b></font>", styles['table_cell'])
                priority_p = Paragraph("High Priority", styles['badge_danger']) if not is_possessed and link.is_mandatory else (Paragraph("Medium Priority", styles['table_cell']) if not is_possessed else Paragraph("Maintained", styles['table_cell']))

                rows.append([
                    Paragraph(f"<b>{sk.name}</b>", styles['table_cell']),
                    Paragraph(sk.category or "Technical", styles['table_cell']),
                    Paragraph(req_type, styles['table_cell']),
                    status_p,
                    priority_p
                ])

        if len(rows) == 1:
            rows.append([Paragraph("No skills mapped for this internship evaluation.", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell'])])

        t_matrix = Table(rows, colWidths=[2.0*inch, 1.8*inch, 1.3*inch, 1.1*inch, 1.1*inch])
        t_matrix.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_matrix)
        story.append(Spacer(1, 14))

        # Recommended Action Plan
        story.append(Paragraph("Actionable Learning Recommendations", styles['h2']))
        recs_text = """
        Based on the Machine Learning Skill Gap Analyzer:
        <br/>1. <b>Prioritize High-Yield Mandatory Deficits:</b> Target high-priority missing skills first before progressing to optional tooling.
        <br/>2. <b>Generate an Automated Learning Roadmap:</b> Leverage the InternAI Roadmap Engine to build topological week-by-week practice modules.
        <br/>3. <b>Re-upload Resume:</b> Once hands-on portfolio projects are finished, parse updated resume to recalculate eligibility scores.
        """
        story.append(Paragraph(recs_text, styles['body']))

        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer

    # =========================================================================
    # D. Learning Roadmap Report
    # =========================================================================
    def generate_roadmap_report(self, user_id: int, roadmap_id: Optional[int] = None) -> io.BytesIO:
        user = db.session.get(User, user_id)
        if not user:
            raise ValueError(f"Student #{user_id} not found.")

        roadmap = None
        if roadmap_id:
            roadmap = LearningRoadmap.query.filter_by(id=roadmap_id, user_id=user_id).first()
        if not roadmap:
            roadmap = LearningRoadmap.query.filter_by(user_id=user_id).order_by(LearningRoadmap.created_at.desc()).first()

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=40,
            rightMargin=40,
            topMargin=40,
            bottomMargin=50
        )
        styles = self._get_styles()
        story = []

        title_text = roadmap.title if roadmap else "AI Personalized Learning Roadmap"
        story.extend(self._build_header(
            "Personalized AI Learning Roadmap Plan",
            f"Curriculum and milestone progression for {user.full_name}",
            styles
        ))

        # Roadmap Metadata Card
        completed_count = sum(1 for m in roadmap.modules if m.is_completed or m.status == 'Completed') if roadmap else 0
        total_count = len(roadmap.modules) if roadmap else 0
        progress_pct = roadmap.completion_percentage if roadmap else 0.0

        meta_data = [
            [
                Paragraph("<b>Roadmap:</b>", styles['bold']), Paragraph(title_text, styles['body']),
                Paragraph("<b>Target Opportunity:</b>", styles['bold']), Paragraph(roadmap.internship.title if roadmap and roadmap.internship else (roadmap.target_role or "Role"), styles['body'])
            ],
            [
                Paragraph("<b>Total Duration:</b>", styles['bold']), Paragraph(f"{roadmap.estimated_duration_weeks or total_count} Weeks", styles['body']) if roadmap else Paragraph("-", styles['body']),
                Paragraph("<b>Completion Progress:</b>", styles['bold']), Paragraph(f"<b>{progress_pct}%</b> ({completed_count}/{total_count} Modules)", styles['badge_success'] if progress_pct >= 50 else styles['table_cell'])
            ]
        ]
        t_meta = Table(meta_data, colWidths=[1.3*inch, 2.4*inch, 1.4*inch, 2.2*inch])
        t_meta.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.palette['bg_light']),
            ('BOX', (0, 0), (-1, -1), 0.75, self.palette['border']),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t_meta)
        story.append(Spacer(1, 14))

        # Modules Breakdown Table
        story.append(Paragraph("Curriculum Modules & Practical Tasks", styles['h2']))

        table_header = [
            Paragraph("Order", styles['table_header']),
            Paragraph("Module Title & Skill", styles['table_header']),
            Paragraph("Duration", styles['table_header']),
            Paragraph("Practical Capstone Task", styles['table_header']),
            Paragraph("Status", styles['table_header'])
        ]
        rows = [table_header]

        if roadmap:
            for mod in sorted(roadmap.modules, key=lambda x: x.order_index or 0):
                status_str = mod.status or ("Completed" if mod.is_completed else "Pending")
                if status_str == 'Completed':
                    status_p = Paragraph("<font color='#15803d'><b>Completed</b></font>", styles['table_cell'])
                elif status_str == 'In Progress':
                    status_p = Paragraph("<font color='#b45309'><b>In Progress</b></font>", styles['table_cell'])
                else:
                    status_p = Paragraph("<font color='#64748b'>Pending</font>", styles['table_cell'])

                rows.append([
                    Paragraph(f"<b>#{mod.order_index or 1}</b>", styles['table_cell']),
                    Paragraph(f"<b>{mod.title}</b><br/><font color='#64748b'>Skill: {mod.skill_name}</font>", styles['table_cell']),
                    Paragraph(f"{mod.estimated_duration_weeks or 1} Wk", styles['table_cell']),
                    Paragraph(mod.practical_task or "Build hands-on milestone project.", styles['table_cell']),
                    status_p
                ])

        if len(rows) == 1:
            rows.append([Paragraph("No modules found in this roadmap.", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell']), Paragraph("-", styles['table_cell'])])

        t_mods = Table(rows, colWidths=[0.6*inch, 2.2*inch, 0.8*inch, 2.6*inch, 1.1*inch])
        t_mods.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_mods)

        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer

    # =========================================================================
    # E. Admin Platform Analytics Report
    # =========================================================================
    def generate_admin_analytics_report(self, days_filter: Optional[str] = None) -> io.BytesIO:
        from services.analytics_service import AnalyticsService
        analytics = AnalyticsService()
        data = analytics.get_admin_overview(days_filter)
        summary = data['summary']

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=40,
            rightMargin=40,
            topMargin=40,
            bottomMargin=50
        )
        styles = self._get_styles()
        story = []

        filter_label = f"Filter Window: {data['filter_applied']}"
        story.extend(self._build_header(
            "Institutional Platform Intelligence Report",
            f"System-wide ML metrics, internship market demand, and student competency distribution &bull; {filter_label}",
            styles
        ))

        # KPI Metrics Table
        kpi_data = [
            [
                Paragraph("<b>Registered Students:</b>", styles['bold']), Paragraph(str(summary['total_students']), styles['body']),
                Paragraph("<b>Active Postings:</b>", styles['bold']), Paragraph(f"{summary['active_internships']} / {summary['total_internships']}", styles['body'])
            ],
            [
                Paragraph("<b>Recommendations Generated:</b>", styles['bold']), Paragraph(str(summary['total_recommendations']), styles['body']),
                Paragraph("<b>Skill Gap Evaluations:</b>", styles['bold']), Paragraph(str(summary['total_skill_gaps']), styles['body'])
            ],
            [
                Paragraph("<b>Enrolled AI Roadmaps:</b>", styles['bold']), Paragraph(str(summary['total_roadmaps']), styles['body']),
                Paragraph("<b>Average Roadmap Progress:</b>", styles['bold']), Paragraph(f"<b>{summary['average_roadmap_completion_pct']}%</b>", styles['badge_success'])
            ]
        ]
        t_kpi = Table(kpi_data, colWidths=[1.8*inch, 1.8*inch, 1.8*inch, 1.9*inch])
        t_kpi.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), self.palette['bg_light']),
            ('BOX', (0, 0), (-1, -1), 0.75, self.palette['border']),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t_kpi)
        story.append(Spacer(1, 14))

        # Top In-Demand Skills Table
        story.append(Paragraph("Marketplace Skills Demand vs Student Skill Gaps", styles['h2']))

        frequent_skills = data.get('frequent_skills', [])
        common_gaps = data.get('common_skill_gaps', [])

        comp_header = [
            Paragraph("Rank", styles['table_header']),
            Paragraph("Top Demanded Skills in Postings", styles['table_header']),
            Paragraph("Posting Demand", styles['table_header']),
            Paragraph("Most Common Student Gaps", styles['table_header']),
            Paragraph("Student Deficit Count", styles['table_header'])
        ]
        comp_rows = [comp_header]

        max_rows = max(len(frequent_skills), len(common_gaps), 1)
        for i in range(min(max_rows, 8)):
            s_name = frequent_skills[i]['skill'] if i < len(frequent_skills) else "-"
            s_cnt = str(frequent_skills[i]['demand_count']) if i < len(frequent_skills) else "-"
            g_name = common_gaps[i]['skill'] if i < len(common_gaps) else "-"
            g_cnt = str(common_gaps[i]['gap_count']) if i < len(common_gaps) else "-"

            comp_rows.append([
                Paragraph(f"#{i+1}", styles['table_cell']),
                Paragraph(f"<b>{s_name}</b>", styles['table_cell']),
                Paragraph(f"{s_cnt} Postings", styles['table_cell']),
                Paragraph(f"<font color='#b91c1c'><b>{g_name}</b></font>", styles['table_cell']),
                Paragraph(f"{g_cnt} Students", styles['table_cell'])
            ])

        t_comp = Table(comp_rows, colWidths=[0.6*inch, 2.2*inch, 1.4*inch, 2.0*inch, 1.1*inch])
        t_comp.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_comp)
        story.append(Spacer(1, 14))

        # Popular Domains Table
        story.append(Paragraph("Opportunities Distributed by Domain", styles['h2']))
        domain_header = [
            Paragraph("Domain / Technical Specialization", styles['table_header']),
            Paragraph("Available Internship Postings", styles['table_header']),
            Paragraph("Market Share", styles['table_header'])
        ]
        domain_rows = [domain_header]
        total_interns = summary['total_internships'] or 1
        for cat in data.get('popular_categories', []):
            pct = round((cat['count'] / total_interns) * 100, 1)
            domain_rows.append([
                Paragraph(f"<b>{cat['category']}</b>", styles['table_cell']),
                Paragraph(f"{cat['count']} Postings", styles['table_cell']),
                Paragraph(f"{pct}%", styles['table_cell'])
            ])

        t_domain = Table(domain_rows, colWidths=[3.2*inch, 2.2*inch, 1.9*inch])
        t_domain.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.palette['primary_dark']),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, self.palette['border']),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, self.palette['bg_light']]),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(t_domain)

        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer
