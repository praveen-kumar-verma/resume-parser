"""Pydantic models for structured resume output."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    linkedin: str | None = None
    github: str | None = None
    portfolio: str | None = None
    confidence: dict[str, float] | None = None


class EducationEntry(BaseModel):
    institution: str | None = None
    degree: str | None = None
    specialization: str | None = None
    graduation_year: str | None = None
    duration: str | None = None
    confidence: float | None = None


class ExperienceEntry(BaseModel):
    company: str | None = None
    designation: str | None = None
    duration: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    confidence: float | None = None


class ProjectEntry(BaseModel):
    title: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    confidence: float | None = None


class CertificationEntry(BaseModel):
    certification_name: str | None = None
    organization: str | None = None
    year: str | None = None
    confidence: float | None = None


class LanguageEntry(BaseModel):
    language: str | None = None
    proficiency: str | None = None
    confidence: float | None = None


class ParsedResume(BaseModel):
    contact: ContactInfo
    education: list[EducationEntry] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    certifications: list[CertificationEntry] = Field(default_factory=list)
    languages: list[LanguageEntry] = Field(default_factory=list)

    def to_json_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable dict with nulls for missing values."""
        return self.model_dump(mode="json", exclude_none=False)
