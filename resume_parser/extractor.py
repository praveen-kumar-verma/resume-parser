"""Structured field extraction from normalized resume text."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from resume_parser.constants import SECTION_HEADER_KEYWORDS
from resume_parser.models import (
    CertificationEntry,
    ContactInfo,
    EducationEntry,
    ExperienceEntry,
    LanguageEntry,
    ParsedResume,
    ProjectEntry,
)
from resume_parser.schemas import ExtractionConfig, TextBlock
from resume_parser.preprocessing import preprocess_resume_text
from resume_parser.transformers import TransformerService
from resume_parser.utils import (
    DEGREE_PATTERN,
    deduplicate_skills,
    extract_date_range,
    extract_email,
    extract_github,
    extract_linkedin,
    extract_phone,
    extract_portfolio,
    extract_years,
    is_section_header,
    looks_like_skill_token,
    split_lines,
    strip_bullet,
)

logger = logging.getLogger(__name__)

LANGUAGE_PROFICIENCY_PATTERN = re.compile(
    r"\b(native|fluent|professional|intermediate|basic|beginner|advanced|bilingual)\b",
    re.IGNORECASE,
)


@dataclass
class SectionMap:
    """Resume text partitioned by section."""

    contact: list[str] = field(default_factory=list)
    experience: list[str] = field(default_factory=list)
    education: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    other: list[str] = field(default_factory=list)


class ResumeExtractor:
    """Orchestrates NLP-backed extraction of structured resume fields."""

    def __init__(
        self,
        transformer_service: TransformerService,
        config: ExtractionConfig | None = None,
    ) -> None:
        self.transformers = transformer_service
        self.config = config or ExtractionConfig()

    def extract(self, raw_text: str) -> ParsedResume:
        text = preprocess_resume_text(raw_text)
        lines = split_lines(text)
        if not lines:
            raise ValueError("Resume text is empty after normalization")

        sections = self._partition_sections(lines)
        entities = self.transformers.extract_entities(text)
        spacy_entities = self.transformers.spacy_entities(text)

        contact = self._extract_contact(sections, lines, entities, spacy_entities)
        education = self._extract_education(sections.education)
        experience = self._extract_experience(sections.experience)
        skills = self._extract_skills(sections.skills, text)
        projects = self._extract_projects(sections.projects)
        certifications = self._extract_certifications(sections.certifications)
        languages = self._extract_languages(sections.languages)

        return ParsedResume(
            contact=contact,
            education=education,
            experience=experience,
            skills=skills,
            projects=projects,
            certifications=certifications,
            languages=languages,
        )

    def _partition_sections(self, lines: list[str]) -> SectionMap:
        keywords = self._merged_section_keywords()
        section_map = SectionMap()
        current_section = "contact"

        for line in lines:
            header_section = self._match_header_keyword(line, keywords)
            if header_section:
                current_section = header_section
                continue

            if is_section_header(line):
                classified, score = self.transformers.classify_section(line)
                mapped = self._map_zero_shot_label(classified)
                if score >= self.config.section_classification_threshold:
                    current_section = mapped
                    continue

            getattr(section_map, current_section).append(line)

        return section_map

    def _merged_section_keywords(self) -> dict[str, tuple[str, ...]]:
        merged = {key: values for key, values in SECTION_HEADER_KEYWORDS.items()}
        for key, values in self.config.extra_section_keywords.items():
            existing = merged.get(key, ())
            merged[key] = tuple(dict.fromkeys([*existing, *values]))
        return merged

    @staticmethod
    def _match_header_keyword(line: str, keywords: dict[str, tuple[str, ...]]) -> str | None:
        normalized = re.sub(r"[^a-z\s]", "", line.lower()).strip()
        for section, terms in keywords.items():
            if normalized in terms or any(term == normalized for term in terms):
                return section
        return None

    @staticmethod
    def _map_zero_shot_label(label: str) -> str:
        mapping = {
            "contact information": "contact",
            "work experience": "experience",
            "education": "education",
            "skills": "skills",
            "projects": "projects",
            "certifications": "certifications",
            "languages": "languages",
            "summary or objective": "other",
            "other": "other",
        }
        return mapping.get(label, "other")

    def _extract_contact(
        self,
        sections: SectionMap,
        all_lines: list[str],
        entities: list,
        spacy_entities: list,
    ) -> ContactInfo:
        # Contact details often appear in the first ~15 lines regardless of sectioning
        contact_text = "\n".join(sections.contact[:20] or all_lines[:20])
        confidence: dict[str, float] = {}

        email = extract_email(contact_text)
        if email:
            confidence["email"] = 0.99

        phone = extract_phone(contact_text)
        if phone:
            confidence["phone"] = 0.95

        linkedin = extract_linkedin(contact_text)
        if linkedin:
            confidence["linkedin"] = 0.98

        github = extract_github(contact_text)
        if github:
            confidence["github"] = 0.98

        portfolio = extract_portfolio(contact_text)
        if portfolio:
            confidence["portfolio"] = 0.85

        full_name = self._infer_name(all_lines, entities, spacy_entities)
        if full_name:
            confidence["full_name"] = 0.75

        return ContactInfo(
            full_name=full_name,
            email=email,
            phone=phone,
            linkedin=linkedin,
            github=github,
            portfolio=portfolio,
            confidence=confidence if self.config.include_confidence else None,
        )

    def _infer_name(self, lines: list[str], entities: list, spacy_entities: list) -> str | None:
        # First line is the strongest signal for candidate name on most resumes
        for line in lines[:3]:
            if extract_email(line) or extract_phone(line) or "http" in line.lower():
                continue
            if "@" in line or "|" in line:
                continue
            words = line.split()
            if 2 <= len(words) <= 5 and len(line) < 60 and not _looks_like_job_title(line):
                return line.title() if line.isupper() else line

        person_entities = [ent for ent in entities if ent.label in {"PER", "PERSON"}]
        person_entities.sort(key=lambda e: e.confidence or 0.0, reverse=True)
        for ent in person_entities:
            candidate = ent.text.split("\n")[0].strip()
            if candidate and not _looks_like_job_title(candidate):
                return candidate.title() if candidate.isupper() else candidate

        spacy_persons = [ent for ent in spacy_entities if ent.label == "PERSON"]
        for ent in spacy_persons:
            candidate = ent.text.split("\n")[0].strip()
            if candidate and not _looks_like_job_title(candidate):
                return candidate
        return None

    def _extract_education(self, lines: list[str]) -> list[EducationEntry]:
        if not lines:
            return []

        entries: list[EducationEntry] = []
        current_lines: list[str] = []

        def flush() -> None:
            if current_lines:
                entry = self._parse_education_entry(current_lines)
                if entry.institution or entry.degree:
                    entries.append(entry)

        for line in lines:
            if self._is_education_boundary(line) and current_lines:
                flush()
                current_lines = [line]
            else:
                current_lines.append(line)
        flush()
        return entries

    def _parse_education_entry(self, lines: list[str]) -> EducationEntry:
        block = " ".join(lines)
        degree_match = DEGREE_PATTERN.search(block)
        years = extract_years(block)
        start, end, duration = extract_date_range(block)

        institution = next((line for line in lines if _looks_like_institution(line)), lines[0])
        degree_line = next((line for line in lines if DEGREE_PATTERN.search(line)), None)
        degree = DEGREE_PATTERN.search(degree_line).group(0) if degree_line else (
            degree_match.group(0) if degree_match else None
        )
        specialization = self._extract_specialization(lines, degree)

        graduation_year = years[-1] if years else (end or None)
        if not duration:
            duration_line = next((line for line in lines if extract_date_range(line)[2]), None)
            duration = extract_date_range(duration_line)[2] if duration_line else None

        return EducationEntry(
            institution=institution,
            degree=degree,
            specialization=specialization,
            graduation_year=graduation_year,
            duration=duration or (f"{start} - {end}" if start and end else None),
            confidence=0.7 if degree else 0.55,
        )

    @staticmethod
    def _extract_specialization(lines: list[str], degree: str | None) -> str | None:
        for line in lines[1:]:
            cleaned = strip_bullet(line)
            if degree and degree.lower() in cleaned.lower():
                remainder = re.sub(re.escape(degree), "", cleaned, flags=re.IGNORECASE).strip(" ,-|")
                remainder = re.sub(r"^of\s+", "", remainder, flags=re.IGNORECASE)
                if remainder:
                    return remainder
            if re.search(r"\b(in|major|specialization|concentration)\b", cleaned, re.IGNORECASE):
                return cleaned
        return None

    def _extract_experience(self, lines: list[str]) -> list[ExperienceEntry]:
        if not lines:
            return []

        entries: list[ExperienceEntry] = []
        current_lines: list[str] = []

        def flush() -> None:
            if current_lines:
                entry = self._parse_experience_entry(current_lines)
                if entry.company or entry.designation:
                    entries.append(entry)

        for line in lines:
            if self._is_experience_boundary(line) and current_lines:
                flush()
                current_lines = [line]
            else:
                current_lines.append(line)
        flush()
        return entries

    def _parse_experience_entry(self, lines: list[str]) -> ExperienceEntry:
        header = lines[0]
        body = list(lines[1:])

        # Dates on the line after the title are common: merge for parsing
        if body and _looks_like_date_only(body[0]):
            header = f"{header} | {body[0]}"
            body = body[1:]

        start, end, duration = extract_date_range(header)
        if not duration:
            start, end, duration = extract_date_range(" ".join(lines))
        if not duration:
            duration_line = next((line for line in body if extract_date_range(line)[2]), None)
            if duration_line:
                start, end, duration = extract_date_range(duration_line)
                body = [line for line in body if line != duration_line]

        company, designation = self._split_company_designation(header)
        responsibilities = [
            strip_bullet(line)
            for line in body
            if strip_bullet(line) and not _looks_like_date_only(line)
        ]

        return ExperienceEntry(
            company=company,
            designation=designation,
            duration=duration,
            start_date=start,
            end_date=end,
            responsibilities=responsibilities,
            confidence=0.72 if company and designation else 0.58,
        )

    @staticmethod
    def _split_company_designation(header: str) -> tuple[str | None, str | None]:
        working = header.strip()
        _, _, duration = extract_date_range(working)
        if duration:
            working = working.replace(duration, "").strip(" |-")

        for separator in (" - ", " | ", " @ "):
            if separator.strip() in working.lower():
                parts = re.split(re.escape(separator), working, maxsplit=1, flags=re.IGNORECASE)
                if len(parts) == 2:
                    left, right = parts[0].strip(), parts[1].strip()
                    if len(left.split()) <= 6:
                        return right, left
                    return left, right

        at_match = re.match(r"(.+?)\s+at\s+(.+)", working, re.IGNORECASE)
        if at_match:
            return at_match.group(2).strip(), at_match.group(1).strip()

        if "," in working:
            title, company = [part.strip() for part in working.split(",", 1)]
            return company, title

        return working, None

    def _extract_skills(self, section_lines: list[str], full_text: str) -> list[str]:
        candidates: list[str] = []

        if section_lines:
            block = " ".join(section_lines)
            candidates.extend(self._split_skill_tokens(block))
        else:
            # Zero-shot may miss a skills header; scan for dense comma-separated technical lines
            for line in split_lines(full_text):
                if line.count(",") >= 2 and len(line) < 300:
                    candidates.extend(self._split_skill_tokens(line))

        candidates = [token for token in candidates if looks_like_skill_token(token)]
        candidates = deduplicate_skills(candidates, self.config.skill_fuzzy_dedup_threshold)

        seed_terms = self.config.skill_seed_terms or _DEFAULT_SKILL_SEEDS
        filtered = self.transformers.semantic_skill_filter(candidates, seed_terms)
        return deduplicate_skills(filtered, self.config.skill_fuzzy_dedup_threshold)

    @staticmethod
    def _split_skill_tokens(text: str) -> list[str]:
        tokens = re.split(r"[,;|/\n•]", text)
        return [strip_bullet(token).strip() for token in tokens if token.strip()]

    def _extract_projects(self, lines: list[str]) -> list[ProjectEntry]:
        if not lines:
            return []

        projects: list[ProjectEntry] = []
        current_title: str | None = None
        description_lines: list[str] = []
        technologies: list[str] = []

        def flush() -> None:
            nonlocal current_title, description_lines, technologies
            if current_title or description_lines:
                projects.append(
                    ProjectEntry(
                        title=current_title,
                        description=" ".join(description_lines) or None,
                        technologies=deduplicate_skills(technologies),
                        confidence=0.65,
                    )
                )
            current_title = None
            description_lines = []
            technologies = []

        for line in lines:
            tech_match = re.search(
                r"(?:technologies|tech stack|built with|using)\s*[:\-]\s*(.+)",
                line,
                re.IGNORECASE,
            )
            if tech_match:
                technologies.extend(self._split_skill_tokens(tech_match.group(1)))
                continue

            if self._looks_like_project_title(line) and (current_title or description_lines):
                flush()
                current_title = strip_bullet(line)
            elif current_title is None:
                current_title = strip_bullet(line)
            else:
                description_lines.append(strip_bullet(line))

        flush()
        return projects

    def _extract_certifications(self, lines: list[str]) -> list[CertificationEntry]:
        if not lines:
            return []

        entries: list[CertificationEntry] = []
        for line in lines:
            cleaned = strip_bullet(line)
            years = extract_years(cleaned)
            year = years[-1] if years else None
            name, organization = self._split_certification(cleaned)
            entries.append(
                CertificationEntry(
                    certification_name=name,
                    organization=organization,
                    year=year,
                    confidence=0.6,
                )
            )
        return entries

    @staticmethod
    def _split_certification(line: str) -> tuple[str | None, str | None]:
        for separator in (" - ", " | ", ", "):
            if separator in line:
                left, right = [part.strip() for part in line.split(separator, 1)]
                return left, right
        return line, None

    def _extract_languages(self, lines: list[str]) -> list[LanguageEntry]:
        if not lines:
            return []

        entries: list[LanguageEntry] = []
        for line in lines:
            for token in re.split(r"[,;|]", line):
                cleaned = strip_bullet(token).strip()
                if not cleaned:
                    continue
                proficiency_match = LANGUAGE_PROFICIENCY_PATTERN.search(cleaned)
                proficiency = proficiency_match.group(0) if proficiency_match else None
                language = LANGUAGE_PROFICIENCY_PATTERN.sub("", cleaned).strip(" :-")
                if language:
                    entries.append(
                        LanguageEntry(
                            language=language,
                            proficiency=proficiency,
                            confidence=0.55,
                        )
                    )
        return entries

    @staticmethod
    def _is_education_boundary(line: str) -> bool:
        return _looks_like_institution(line) and bool(DEGREE_PATTERN.search(line) is False)

    @staticmethod
    def _is_experience_boundary(line: str) -> bool:
        has_date = bool(extract_date_range(line)[2])
        has_separator = any(sep in line for sep in (" - ", " | ", " at ", " @ ", ","))
        has_title = _looks_like_job_title(line) or bool(re.search(r"engineer|developer|manager|analyst", line, re.I))
        return has_date and has_separator and has_title

    @staticmethod
    def _looks_like_project_title(line: str) -> bool:
        cleaned = strip_bullet(line)
        return len(cleaned) < 80 and not cleaned.endswith(".")

_DEFAULT_SKILL_SEEDS: tuple[str, ...] = (
    "python",
    "java",
    "javascript",
    "sql",
    "aws",
    "docker",
    "kubernetes",
    "machine learning",
    "nlp",
    "react",
    "node.js",
    "communication",
    "leadership",
    "project management",
    "agile",
    "scrum",
    "excel",
    "data analysis",
)


def _looks_like_institution(line: str) -> bool:
    return bool(
        re.search(
            r"\b(university|college|institute|school|academy|polytechnic)\b",
            line,
            re.IGNORECASE,
        )
    )


def _looks_like_job_title(line: str) -> bool:
    return bool(
        re.search(
            r"\b(engineer|developer|manager|analyst|architect|consultant|intern|director|lead)\b",
            line,
            re.IGNORECASE,
        )
    )


def _looks_like_date_only(line: str) -> bool:
    cleaned = strip_bullet(line).strip()
    if not extract_date_range(cleaned)[2]:
        return False
    without_date = extract_date_range(cleaned)[2]
    remainder = cleaned.replace(without_date, "").strip(" |-")
    return len(remainder) < 3
