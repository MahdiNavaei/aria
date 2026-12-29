"""
Profile Builder for ARIA.

Builds UserProfile from resume files (PDF, DOCX), manual input, or merges multiple profiles.
"""

from __future__ import annotations

import logging
import re
import uuid
from pathlib import Path
from typing import Any

from aria.core.user_context.schema import (
    Education,
    Experience,
    Location,
    ProfileSource,
    RemotePreference,
    Skill,
    SkillLevel,
    UserProfile,
)

logger = logging.getLogger(__name__)

# 50+ common tech skills for extraction
TECH_SKILLS = {
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
    "react", "vue", "angular", "node.js", "django", "flask", "fastapi",
    "spring", "express", "html", "css", "sass", "tailwind", "next.js",
    "sql", "postgresql", "mysql", "mongodb", "redis", "elasticsearch",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "keras",
    "docker", "kubernetes", "aws", "azure", "gcp", "terraform", "ansible",
    "jenkins", "gitlab", "github actions", "ci/cd",
    "git", "linux", "agile", "scrum", "rest api", "graphql", "microservices",
    "kafka", "rabbitmq", "celery", "airflow", "spark",
}

SECTION_HEADERS: dict[str, set[str]] = {
    "summary": {"summary", "about", "profile", "objective", "professional summary"},
    "experience": {
        "experience",
        "professional experience",
        "work experience",
        "work history",
        "employment",
        "career history",
    },
    "education": {"education", "academic background", "academics"},
    "skills": {"skills", "technical skills", "core skills", "competencies"},
    "certifications": {"certifications", "certification", "certificates", "certificate"},
    "projects": {"projects", "highlighted projects", "selected projects"},
}


class ProfileBuilder:
    """Builds UserProfile from various sources."""

    def __init__(self, user_id: str) -> None:
        self.user_id = user_id

    def from_resume(self, file_path: str) -> UserProfile:
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Resume not found: {file_path}")

        if path.suffix.lower() == ".pdf":
            text = self._extract_pdf(path)
        elif path.suffix.lower() in {".docx", ".doc"}:
            text = self._extract_docx(path)
        elif path.suffix.lower() == ".txt":
            text = path.read_text(encoding="utf-8")
        else:
            raise ValueError(f"Unsupported file type: {path.suffix}")

        sections = self._parse_sections(text)
        name = self._extract_name(sections, text)
        contact = self._extract_contact(text)
        skills = self._extract_skills(text)
        experience = self._extract_experience(sections)
        education = self._extract_education(sections)

        profile = UserProfile(
            profile_id=f"profile_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            display_name=name or "Unknown",
            headline=self._guess_headline(experience),
            summary=sections.get("summary") or sections.get("about"),
            email=contact.get("email"),
            phone=contact.get("phone"),
            linkedin_url=contact.get("linkedin"),
            skills=skills,
            experience=experience,
            education=education,
            resume_file_path=str(path.absolute()),
            source=ProfileSource.RESUME_PARSE,
        )
        logger.info("Profile built from resume: %s skills, %s experience", len(skills), len(experience))
        return profile

    def from_manual(self, data: dict[str, Any]) -> UserProfile:
        return UserProfile(
            profile_id=f"profile_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            source=ProfileSource.MANUAL,
            **data,
        )

    def merge(self, *profiles: UserProfile) -> UserProfile:
        if not profiles:
            raise ValueError("At least one profile required")
        merged = UserProfile(
            profile_id=f"profile_{uuid.uuid4().hex[:12]}",
            user_id=self.user_id,
            display_name=profiles[0].display_name,
            source=ProfileSource.MERGED,
        )
        all_skills: set[Skill] = set()
        all_exp: list[Experience] = []
        all_edu: list[Education] = []

        for p in profiles:
            if p.display_name:
                merged.display_name = p.display_name
            if p.headline:
                merged.headline = p.headline
            if p.summary:
                merged.summary = p.summary
            if p.email:
                merged.email = p.email
            if p.phone:
                merged.phone = p.phone
            if p.linkedin_url:
                merged.linkedin_url = p.linkedin_url
            if p.github_url:
                merged.github_url = p.github_url
            if p.location:
                merged.location = p.location
            if p.job_preferences:
                merged.job_preferences = p.job_preferences
            all_skills.update(p.skills)
            all_exp.extend(p.experience)
            all_edu.extend(p.education)

        merged.skills = list(all_skills)
        merged.experience = all_exp
        merged.education = all_edu
        return merged

    # ===== PDF/DOCX extraction =====

    def _extract_pdf(self, path: Path) -> str:
        try:
            import pypdfium2 as pdfium
            pdf = pdfium.PdfDocument(str(path))
            try:
                parts = []
                for page in pdf:
                    tp = page.get_textpage()
                    parts.append(tp.get_text_bounded())
                return "\n".join(parts)
            finally:
                close = getattr(pdf, "close", None)
                if callable(close):
                    try:
                        close()
                    except Exception as exc:  # noqa: BLE001
                        logger.debug("Failed to close pypdfium2 document %s: %s", path, exc)
        except ImportError as exc:
            logger.debug("pypdfium2 not available; falling back to PyPDF2: %s", exc)
        except Exception as exc:  # noqa: BLE001
            logger.warning("pypdfium2 extraction failed for %s; falling back to PyPDF2: %s", path, exc)
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except ImportError as exc:
            raise ImportError("Install pypdfium2 or PyPDF2 for PDF parsing") from exc
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"Failed to parse PDF resume: {path}") from exc

    def _extract_docx(self, path: Path) -> str:
        try:
            from docx import Document
            doc = Document(str(path))
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            raise ImportError("Install python-docx for DOCX parsing")

    # ===== Section parsing =====

    def _parse_sections(self, text: str) -> dict[str, str]:
        sections: dict[str, str] = {}
        lines = text.split("\n")
        current_section = "header"
        current_content: list[str] = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            section_name = self._detect_section_header(line)
            if section_name is not None:
                if current_content:
                    sections[current_section] = "\n".join(current_content)
                current_section = section_name
                current_content = []
                continue
            current_content.append(line)
        if current_content:
            sections[current_section] = "\n".join(current_content)
        return sections

    @staticmethod
    def _detect_section_header(line: str) -> str | None:
        normalized = re.sub(r"[^a-z\s]", " ", line.lower())
        normalized = " ".join(normalized.split())
        if not normalized or len(normalized) > 64:
            return None

        for section_name, aliases in SECTION_HEADERS.items():
            if normalized in aliases:
                return section_name

        return None

    def _extract_name(self, sections: dict, full_text: str) -> str | None:
        header = sections.get("header", full_text.split("\n")[0] if full_text else "")
        for line in header.strip().split("\n")[:3]:
            line = line.strip()
            if line and not re.search(r"\d", line):
                words = line.split()
                if 2 <= len(words) <= 5:
                    return line
        return None

    def _extract_contact(self, text: str) -> dict[str, str | None]:
        contact: dict[str, str | None] = {"email": None, "phone": None, "linkedin": None}
        m = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
        if m:
            contact["email"] = m.group()
        m = re.search(r"[\+\d][\d\s\-\(\)]{8,15}\d", text)
        if m:
            contact["phone"] = m.group()
        m = re.search(r"linkedin\.com/in/[\w-]+", text, re.I)
        if m:
            contact["linkedin"] = f"https://{m.group()}"
        return contact

    def _extract_skills(self, text: str) -> list[Skill]:
        skills = []
        text_lower = text.lower()
        for skill_name in TECH_SKILLS:
            if skill_name in text_lower:
                level = self._guess_skill_level(skill_name, text_lower)
                display = skill_name.title() if len(skill_name) > 3 else skill_name.upper()
                skills.append(Skill(name=display, level=level, category="technical"))
        return skills

    def _guess_skill_level(self, skill: str, text: str) -> SkillLevel:
        pattern = rf"(\d+)\+?\s*years?\s*(?:of\s*)?(?:experience\s*(?:with|in))?\s*{re.escape(skill)}"
        m = re.search(pattern, text, re.I)
        if m:
            years = int(m.group(1))
            if years >= 5:
                return SkillLevel.EXPERT
            if years >= 3:
                return SkillLevel.ADVANCED
            if years >= 1:
                return SkillLevel.INTERMEDIATE
            return SkillLevel.BEGINNER
        return SkillLevel.INTERMEDIATE

    def _extract_experience(self, sections: dict) -> list[Experience]:
        experience = []
        exp_text = sections.get("experience", "")
        if not exp_text:
            return experience
        lines = exp_text.split("\n")
        current_exp: Experience | None = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            cleaned_line = line.lstrip("•*- ").strip()
            date_match = re.search(
                r"((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*\d{4})\s*[-\u2013\u2014]\s*((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*\d{4}|present|current)",
                cleaned_line,
                re.I,
            )
            if date_match:
                if current_exp:
                    experience.append(current_exp)
                start_date = self._normalize_date(date_match.group(1))
                end_raw = date_match.group(2)
                end_date = None if end_raw.lower() in {"present", "current"} else self._normalize_date(end_raw)
                title_company = cleaned_line[: date_match.start()].strip()
                parts = self._split_title_company(title_company)
                current_exp = Experience(
                    company=parts[1],
                    title=parts[0],
                    start_date=start_date,
                    end_date=end_date,
                )
            elif current_exp:
                current_exp.description = (current_exp.description or "") + f"\n{cleaned_line}"
        if current_exp:
            experience.append(current_exp)
        return experience

    @staticmethod
    def _split_title_company(title_company: str) -> tuple[str, str]:
        cleaned = title_company.strip(" |-–—:")
        if not cleaned:
            return "Unknown", "Unknown"

        if "|" in cleaned:
            parts = [part.strip() for part in cleaned.split("|") if part.strip()]
            if len(parts) >= 2:
                return parts[0], parts[1]
            return parts[0], "Unknown"

        for separator in (" at ", " @ ", " - ", ", "):
            if separator in cleaned:
                left, right = cleaned.split(separator, maxsplit=1)
                title = left.strip() or "Unknown"
                company = right.strip() or "Unknown"
                return title, company

        return cleaned, "Unknown"

    def _normalize_date(self, date_str: str) -> str:
        months = {"jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06", "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12"}
        date_str = date_str.lower().strip()
        for name, num in months.items():
            if name in date_str:
                year_m = re.search(r"\d{4}", date_str)
                if year_m:
                    return f"{year_m.group()}-{num}"
        year_m = re.search(r"\d{4}", date_str)
        return f"{year_m.group()}-01" if year_m else date_str

    def _extract_education(self, sections: dict) -> list[Education]:
        education = []
        edu_text = sections.get("education", "")
        if not edu_text:
            return education
        degree_patterns = [
            (r"(ph\.?d\.?|doctor)", "PhD"),
            (r"(m\.?s\.?|master)", "MS"),
            (r"(b\.?s\.?|b\.?a\.?|bachelor)", "BS"),
        ]
        for raw_line in edu_text.split("\n"):
            line = raw_line.strip().lstrip("•*- ").strip()
            if not line:
                continue
            degree = None
            field = None
            institution = None
            start_date = None
            end_date = None

            for pat, canonical in degree_patterns:
                m = re.search(pat, line, re.I)
                if m:
                    degree = canonical
                    fm = re.search(rf"{pat}\s+(?:in|of)?\s+([A-Za-z\s]+)", line, re.I)
                    if fm:
                        field = fm.group(1).strip() if fm.lastindex and fm.lastindex >= 1 else None
                    break

            pipe_parts = [part.strip() for part in line.split("|") if part.strip()]
            if len(pipe_parts) >= 2:
                institution = pipe_parts[1]

            if institution is None:
                for part in re.split(r",|\n", line):
                    part = part.strip()
                    if part and any(kw in part.lower() for kw in ("university", "college", "institute")):
                        institution = part
                        break

            year_matches = re.findall(r"\d{4}", line)
            if year_matches:
                start_date = year_matches[0]
                end_date = None if re.search(r"\b(present|current)\b", line, re.I) else year_matches[-1]

            if degree or institution:
                education.append(
                    Education(
                        institution=institution or "Unknown",
                        degree=degree or "Degree",
                        field_of_study=field,
                        start_date=start_date,
                        end_date=end_date,
                    ),
                )
        return education

    def _guess_headline(self, experience: list[Experience]) -> str | None:
        if not experience:
            return None
        current = next((e for e in experience if e.is_current), None)
        if current:
            return f"{current.title} at {current.company}"
        return f"Former {experience[0].title}" if experience else None


def get_profile_builder(user_id: str) -> ProfileBuilder:
    return ProfileBuilder(user_id)
