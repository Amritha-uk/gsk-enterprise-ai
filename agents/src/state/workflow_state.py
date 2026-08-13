"""LangGraph state schema for the regulatory document pipeline:

User -> Supervisor -> Planner -> Conditional Router -> Retrieval Agent ->
Drafting Agent -> Verification Agent -> Compliance Agent -> Risk Assessment
Agent -> Reviewer Preparation -> [graph ends here; Human Approval + Publish
are performed by the backend API against the same Cosmos record — see
backend/src/domain/entities/workflow_execution.py].

Kept as a TypedDict (LangGraph's native state shape) rather than importing
the backend's dataclasses — agents and backend are independently deployable
services that interoperate through the shared Cosmos DB document contract,
not shared code.
"""

from typing import Annotated, Literal, TypedDict

from langgraph.graph.message import add_messages

WorkflowStage = Literal[
    "submitted",
    "supervisor",
    "planner",
    "routing",
    "retrieval",
    "drafting",
    "verification",
    "compliance",
    "risk_assessment",
    "reviewer_preparation",
    "human_approval_pending",
    "failed",
]

RiskLevel = Literal["low", "medium", "high", "critical"]


class RetrievedChunk(TypedDict):
    document_id: str
    content: str
    score: float
    source_uri: str


class ComplianceFinding(TypedDict):
    rule: str
    passed: bool
    detail: str


class WorkflowGraphState(TypedDict, total=False):
    workflow_id: str
    document_id: str
    thread_id: str
    source_text: str
    current_stage: WorkflowStage

    plan: str
    retrieved_chunks: list[RetrievedChunk]
    draft_content: str
    verification_notes: str
    verification_passed: bool
    draft_attempts: int
    compliance_findings: list[ComplianceFinding]
    compliance_passed: bool
    risk_level: RiskLevel
    risk_rationale: str
    reviewer_summary: str

    error: str | None
    messages: Annotated[list, add_messages]
