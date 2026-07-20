from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from chalktrace.product import AuthContext, ProductDatabase, session_token_digest


def _owner_context(organization_id: str, user_id: str, name: str) -> AuthContext:
    return AuthContext(
        user_id=user_id,
        email=f"{user_id}@example.test",
        display_name=name,
        organization_id=organization_id,
        organization_name=name,
        organization_slug=name.casefold().replace(" ", "-"),
        role="owner",
    )


def test_organization_owner_controls_courses_created_by_educators_and_other_tenants_do_not(
    tmp_path: Path,
) -> None:
    database = ProductDatabase(tmp_path / "product.db")
    organization_id, owner_id = database.create_owner(
        organization_name="Northstar Academy",
        email="owner@northstar.test",
        display_name="Northstar Owner",
        password_hash="not-used-in-this-database-test",
    )
    owner = _owner_context(organization_id, owner_id, "Northstar Academy")
    invitation_code = "educator-invitation"
    database.create_invitation(
        owner,
        code_digest=session_token_digest(invitation_code),
        role="educator",
        course_id=None,
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        max_uses=1,
    )
    _, educator_id = database.create_invited_user(
        email="educator@northstar.test",
        display_name="Course Educator",
        password_hash="not-used-in-this-database-test",
        code_digest=session_token_digest(invitation_code),
    )
    educator = AuthContext(
        user_id=educator_id,
        email="educator@northstar.test",
        display_name="Course Educator",
        organization_id=organization_id,
        organization_name="Northstar Academy",
        organization_slug="northstar-academy",
        role="educator",
    )
    course = database.create_course(
        educator, title="Educator-created mechanics", description="Tenant ownership test"
    )

    owner_courses = database.list_courses(owner)
    assert owner_courses[0]["course_id"] == course["course_id"]
    assert owner_courses[0]["role"] == "owner"
    database.require_course_role(owner, course["course_id"], {"owner"})

    learner_code = "learner-invitation"
    database.create_invitation(
        owner,
        code_digest=session_token_digest(learner_code),
        role="learner",
        course_id=course["course_id"],
        expires_at=(datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        max_uses=1,
    )
    _, learner_id = database.create_invited_user(
        email="learner@northstar.test",
        display_name="Course Learner",
        password_hash="not-used-in-this-database-test",
        code_digest=session_token_digest(learner_code),
    )
    learner = AuthContext(
        user_id=learner_id,
        email="learner@northstar.test",
        display_name="Course Learner",
        organization_id=organization_id,
        organization_name="Northstar Academy",
        organization_slug="northstar-academy",
        role="learner",
    )
    assert database.list_published(learner, course["course_id"]) == []
    with pytest.raises(PermissionError, match="course role"):
        database.list_sources(learner, course["course_id"])

    other_org_id, other_owner_id = database.create_owner(
        organization_name="Separate Academy",
        email="owner@separate.test",
        display_name="Separate Owner",
        password_hash="not-used-in-this-database-test",
    )
    other_owner = _owner_context(other_org_id, other_owner_id, "Separate Academy")
    assert database.list_courses(other_owner) == []
    with pytest.raises(KeyError, match="Course not found"):
        database.course(other_owner, course["course_id"])
