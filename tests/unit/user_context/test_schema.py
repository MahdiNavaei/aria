"""Tests for user context schemas."""

import pytest
from datetime import UTC, datetime, timedelta
from aria.core.user_context.schema import (
    LanguageCode, ResponseStyle, SkillLevel, RemotePreference, ProfileSource,
    Location, Skill, Experience, Education, Certification, LanguageSkill,
    SalaryExpectation, JobPreferences,
    UserIdentity, UserProfile, UserPreferences, InteractionRecord, SessionContext,
)


class TestEnums:
    def test_language_codes(self):
        assert LanguageCode.FA.value == "fa"
        assert LanguageCode.EN.value == "en"

    def test_skill_levels(self):
        assert len(SkillLevel) == 4

    def test_remote_preference(self):
        assert len(RemotePreference) == 4

    def test_profile_source(self):
        assert len(ProfileSource) == 4


class TestSkill:
    def test_equality(self):
        s1 = Skill(name="Python")
        s2 = Skill(name="python")
        assert s1 == s2

    def test_hash(self):
        s1 = Skill(name="Python")
        s2 = Skill(name="python")
        assert hash(s1) == hash(s2)

    def test_set_dedup(self):
        skills = {Skill(name="Python"), Skill(name="python"), Skill(name="Java")}
        assert len(skills) == 2


class TestExperience:
    def test_is_current(self):
        exp = Experience(company="Google", title="SWE", start_date="2020-01")
        assert exp.is_current

    def test_is_not_current(self):
        exp = Experience(company="Google", title="SWE", start_date="2020-01", end_date="2023-06")
        assert not exp.is_current

    def test_duration_years(self):
        exp = Experience(company="Google", title="SWE", start_date="2020-01", end_date="2023-01")
        assert 2.5 < exp.duration_years < 3.5


class TestUserIdentity:
    def test_creation(self):
        identity = UserIdentity(user_id="u1", name="Ali")
        assert identity.user_id == "u1"
        assert identity.name == "Ali"

    def test_touch(self):
        identity = UserIdentity(user_id="u1", name="Ali")
        old = identity.last_active_at
        identity.touch()
        assert identity.last_active_at >= old


class TestUserProfile:
    def test_get_top_skills(self):
        skills = [
            Skill(name="Python", level=SkillLevel.EXPERT, years=5),
            Skill(name="Java", level=SkillLevel.BEGINNER, years=1),
            Skill(name="Go", level=SkillLevel.ADVANCED, years=3),
        ]
        profile = UserProfile(profile_id="p1", user_id="u1", display_name="Ali", skills=skills)
        top = profile.get_top_skills(2)
        assert len(top) == 2
        assert top[0].name == "Python"

    def test_get_current_position(self):
        exps = [
            Experience(company="Old Co", title="Junior", start_date="2018-01", end_date="2020-01"),
            Experience(company="Current Co", title="Senior", start_date="2020-01"),
        ]
        profile = UserProfile(profile_id="p1", user_id="u1", display_name="Ali", experience=exps)
        current = profile.get_current_position()
        assert current is not None
        assert current.company == "Current Co"

    def test_no_current_position(self):
        exps = [Experience(company="Old", title="Dev", start_date="2018-01", end_date="2020-01")]
        profile = UserProfile(profile_id="p1", user_id="u1", display_name="Ali", experience=exps)
        assert profile.get_current_position() is None


class TestUserPreferences:
    def test_defaults(self):
        prefs = UserPreferences.defaults("u1")
        assert prefs.user_id == "u1"
        assert prefs.language == LanguageCode.FA
        assert prefs.confirm_before_submit is True

    def test_domain_prefs(self):
        prefs = UserPreferences.defaults("u1")
        prefs.set_domain_pref("job_apply", "max_per_day", 10)
        assert prefs.get_domain_pref("job_apply", "max_per_day") == 10
        assert prefs.get_domain_pref("job_apply", "nonexistent", "default") == "default"


class TestSessionContext:
    def test_add_message(self):
        sess = SessionContext(session_id="s1", user_id="u1")
        sess.add_message("user", "Hello")
        sess.add_message("assistant", "Hi!")
        assert len(sess.conversation_history) == 2
        assert sess.conversation_history[0]["role"] == "user"

    def test_get_recent_messages(self):
        sess = SessionContext(session_id="s1", user_id="u1")
        for i in range(15):
            sess.add_message("user", f"msg_{i}")
        recent = sess.get_recent_messages(5)
        assert len(recent) == 5
        assert recent[0]["content"] == "msg_10"

    def test_is_expired(self):
        sess = SessionContext(session_id="s1", user_id="u1")
        sess.last_activity_at = datetime.now(UTC) - timedelta(minutes=120)
        assert sess.is_expired(60)

    def test_is_not_expired(self):
        sess = SessionContext(session_id="s1", user_id="u1")
        assert not sess.is_expired(60)
