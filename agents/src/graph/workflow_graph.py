"""Builds the compiled LangGraph StateGraph implementing the platform's core
agent pipeline:

  User -> Supervisor -> Planner -> Conditional Router -> Retrieval Agent ->
  Drafting Agent -> Verification Agent -> Compliance Agent -> Risk Assessment
  Agent -> Reviewer Preparation -> [Human Approval -> Publish happen outside
  this graph, in the backend API]

The graph is compiled once per process (agents/src/worker.py) with a
checkpointer keyed by the workflow's thread_id, so a crashed/restarted worker
resumes exactly where it left off instead of reprocessing from scratch."""

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, StateGraph

from config import AgentSettings
from llm.azure_chat_openai_factory import build_chat_model
from nodes.compliance_agent import ComplianceAgentNode
from nodes.drafting_agent import DraftingAgentNode
from nodes.planner import PlannerNode
from nodes.retrieval_agent import RetrievalAgentNode
from nodes.reviewer_preparation import ReviewerPreparationNode
from nodes.risk_assessment_agent import RiskAssessmentAgentNode
from nodes.router import route_after_router, router_node
from nodes.supervisor import supervisor_node
from nodes.verification_agent import VerificationAgentNode, route_after_verification
from state.workflow_state import WorkflowGraphState
from tools.retrieval_tools import RetrievalTool


def build_workflow_graph(settings: AgentSettings, checkpointer: BaseCheckpointSaver):
    reasoning_model = build_chat_model(
        settings.azure_openai_endpoint,
        settings.azure_openai_api_version,
        settings.model_deployment_reasoning,
        settings.azure_client_id,
    )
    fast_model = build_chat_model(
        settings.azure_openai_endpoint,
        settings.azure_openai_api_version,
        settings.model_deployment_fast,
        settings.azure_client_id,
        temperature=0.0,
    )
    retrieval_tool = RetrievalTool(
        search_endpoint=settings.azure_ai_search_endpoint,
        index_name=settings.azure_ai_search_index,
        openai_endpoint=settings.azure_openai_endpoint,
        openai_api_version=settings.azure_openai_api_version,
        embedding_deployment=settings.model_deployment_embedding,
        client_id=settings.azure_client_id,
    )

    graph = StateGraph(WorkflowGraphState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("planner", PlannerNode(fast_model))
    graph.add_node("router", router_node)
    graph.add_node("retrieval", RetrievalAgentNode(retrieval_tool))
    graph.add_node("drafting", DraftingAgentNode(reasoning_model))
    graph.add_node("verification", VerificationAgentNode(fast_model))
    graph.add_node("compliance", ComplianceAgentNode(reasoning_model, settings.compliance_rules))
    graph.add_node("risk_assessment", RiskAssessmentAgentNode(reasoning_model))
    graph.add_node("reviewer_preparation", ReviewerPreparationNode(fast_model))

    graph.set_entry_point("supervisor")

    graph.add_conditional_edges(
        "supervisor",
        lambda s: "failed" if s.get("current_stage") == "failed" else "planner",
        {"planner": "planner", "failed": END},
    )
    graph.add_edge("planner", "router")
    graph.add_conditional_edges(
        "router", route_after_router, {"retrieval": "retrieval", "drafting": "drafting"}
    )
    graph.add_edge("retrieval", "drafting")
    graph.add_edge("drafting", "verification")
    graph.add_conditional_edges(
        "verification", route_after_verification, {"drafting": "drafting", "compliance": "compliance"}
    )
    graph.add_edge("compliance", "risk_assessment")
    graph.add_edge("risk_assessment", "reviewer_preparation")
    graph.add_edge("reviewer_preparation", END)

    return graph.compile(checkpointer=checkpointer)
