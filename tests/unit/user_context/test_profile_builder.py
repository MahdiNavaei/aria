"""Tests for ProfileBuilder."""

import pytest
from aria.core.user_context.profile_builder import ProfileBuilder
from aria.core.user_context.schema import ProfileSource, SkillLevel, UserProfile, Skill, Experience


@pytest.fixture
def builder():
    return ProfileBuilder("test_user")


class TestSkillExtraction:
    def test_extract_common_skills(self, builder):
        text = "Expert in Python, Docker, and Kubernetes with 5 years experience in AWS"
        skills = builder._extract_skills(text)
        names = {s.name.lower() for s in skills}
        assert "python" in names
        assert "docker" in names
        assert "kubernetes" in names
        assert "aws" in names

    def test_skill_level_from_years(self, builder):
        text = "8 years experience with python"
        level = builder._guess_skill_level("python", text.lower())
        assert level == SkillLevel.EXPERT

    def test_default_level(self, builder):
        text = "uses python for data"
        level = builder._guess_skill_level("python", text.lower())
        assert level == SkillLevel.INTERMEDIATE


class TestContactExtraction:
    def test_extract_email(self, builder):
        text = "Contact me at ali@example.com for details"
        contact = builder._extract_contact(text)
        assert contact["email"] == "ali@example.com"

    def test_extract_linkedin(self, builder):
        text = "Profile: linkedin.com/in/ali-karimi"
        contact = builder._extract_contact(text)
        assert contact["linkedin"] == "https://linkedin.com/in/ali-karimi"

    def test_no_contact(self, builder):
        contact = builder._extract_contact("No contact info here")
        assert contact["email"] is None


class TestSectionParsing:
    def test_parse_sections(self, builder):
        text = "Ali Karimi\nSoftware Engineer\nSummary\nExperienced developer with 5 years in Python.\nExperience\nSenior SWE at Google Jan 2020 - Present\nBuilt microservices.\nEducation\nBS in Computer Science, MIT"
        sections = builder._parse_sections(text)
        assert "summary" in sections
        assert "experience" in sections
        assert "education" in sections

    def test_extract_name(self, builder):
        sections = {"header": "Ali Karimi\nSoftware Engineer"}
        name = builder._extract_name(sections, "")
        assert name == "Ali Karimi"

    def test_parse_sections_detects_professional_experience(self, builder):
        text = (
            "Mahdi Navaei\n"
            "Senior AI Engineer\n"
            "Professional Experience\n"
            "Senior AI Engineer | Example Co - Feb 2025 – Dec 2025\n"
            "Built production systems.\n"
        )
        sections = builder._parse_sections(text)
        assert "experience" in sections
        assert "Senior AI Engineer | Example Co" in sections["experience"]


class TestExperienceExtraction:
    def test_extract_experience_from_pipe_format(self, builder):
        sections = {
            "experience": (
                "Senior AI Engineer | Example Co - Feb 2025 – Dec 2025\n"
                "Built production systems."
            ),
        }
        entries = builder._extract_experience(sections)
        assert len(entries) == 1
        assert entries[0].title == "Senior AI Engineer"
        assert entries[0].company == "Example Co"
        assert entries[0].start_date == "2025-02"
        assert entries[0].end_date == "2025-12"


class TestEducationExtraction:
    def test_extract_education_from_pipe_format(self, builder):
        sections = {
            "education": "M.Sc. in Artificial Intelligence | Islamic Azad University | 2024 – Present",
        }
        entries = builder._extract_education(sections)
        assert len(entries) == 1
        assert entries[0].degree == "MS"
        assert entries[0].institution == "Islamic Azad University"
        assert entries[0].start_date == "2024"
        assert entries[0].end_date is None


class TestDateNormalization:
    def test_month_year(self, builder):
        assert builder._normalize_date("Jan 2020") == "2020-01"
        assert builder._normalize_date("December 2023") == "2023-12"

    def test_year_only(self, builder):
        assert builder._normalize_date("2020") == "2020-01"


class TestFromManual:
    def test_create(self, builder):
        profile = builder.from_manual({"display_name": "Ali"})
        assert profile.display_name == "Ali"
        assert profile.source == ProfileSource.MANUAL
        assert profile.user_id == "test_user"


class TestMerge:
    def test_merge_two(self, builder):
        p1 = UserProfile(profile_id="p1", user_id="u1", display_name="Ali", skills=[Skill(name="Python")])
        p2 = UserProfile(profile_id="p2", user_id="u1", display_name="Ali K.", skills=[Skill(name="Java"), Skill(name="Python")])
        merged = builder.merge(p1, p2)
        assert merged.display_name == "Ali K."
        assert merged.source == ProfileSource.MERGED
        skill_names = {s.name.lower() for s in merged.skills}
        assert "python" in skill_names
        assert "java" in skill_names

    def test_merge_empty_raises(self, builder):
        with pytest.raises(ValueError):
            builder.merge()


class TestHeadlineGuess:
    def test_current_job(self, builder):
        exps = [Experience(company="Google", title="SWE", start_date="2020-01")]
        assert builder._guess_headline(exps) == "SWE at Google"

    def test_no_experience(self, builder):
        assert builder._guess_headline([]) is None
