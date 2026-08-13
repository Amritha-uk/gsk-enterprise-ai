"""Tests for the deterministic (non-LLM) routing logic — the Conditional
Router and the Verification retry gate. Both are pure functions over state,
so no LLM/Azure mocking is required."""

from nodes.router import route_after_router
from nodes.verification_agent import MAX_DRAFT_ATTEMPTS, route_after_verification


def test_router_sends_short_simple_text_straight_to_drafting():
    state = {"source_text": "Approve label update: change dosage from 10mg to 20mg."}
    assert route_after_router(state) == "drafting"


def test_router_sends_long_text_to_retrieval():
    state = {"source_text": "x" * 600}
    assert route_after_router(state) == "retrieval"


def test_router_sends_precedent_reference_to_retrieval_even_if_short():
    state = {"source_text": "See prior submission for CFR guidance."}
    assert route_after_router(state) == "retrieval"


def test_verification_passed_routes_to_compliance():
    state = {"verification_passed": True, "draft_attempts": 1}
    assert route_after_verification(state) == "compliance"


def test_verification_failed_under_budget_retries_drafting():
    state = {"verification_passed": False, "draft_attempts": 1}
    assert route_after_verification(state) == "drafting"


def test_verification_failed_at_budget_proceeds_to_compliance_anyway():
    state = {"verification_passed": False, "draft_attempts": MAX_DRAFT_ATTEMPTS}
    assert route_after_verification(state) == "compliance"
