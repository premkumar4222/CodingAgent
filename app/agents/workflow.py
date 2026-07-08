import logging
from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END

from app.agents.state import AgentState
from app.agents.intent.agent import run_intent_agent
from app.agents.retrieval.agent import run_retrieval_agent
from app.agents.ontology.agent import run_ontology_agent
from app.agents.knowledge_graph.agent import run_knowledge_graph_agent
from app.agents.context.agent import run_context_layer_agent
from app.agents.planner.agent import run_planning_agent
from app.agents.generator.agent import run_generator_agent
from app.agents.validator.agent import run_validator_agent
from app.agents.tester.agent import run_testing_agent
from app.agents.documentation.agent import run_documentation_agent

logger = logging.getLogger(__name__)

def validation_router(state: AgentState) -> Literal["tester_doc_branch", "generator"]:
    """Decides whether to proceed or loop back for code self-correction based on validator output."""
    val = state.get("validation", {})
    status = val.get("status", True)
    iterations = state.get("iteration_count", 0)
    
    if status:
        logger.info("Validation passed. Routing to testing and documentation...")
        return "tester_doc_branch"
    else:
        if iterations < 2:
            logger.info(f"Validation failed (Iteration {iterations}). Routing back to Code Generation for self-correction...")
            return "generator"
        else:
            logger.warning("Validation failed but iteration limit reached. Proceeding to QA and output...")
            return "tester_doc_branch"

def build_workflow():
    """Builds and compiles the LangGraph StateGraph connecting all 10 independent agents."""
    logger.info("Building LangGraph multi-agent StateGraph...")
    workflow = StateGraph(AgentState)
    
    # 1. Define nodes
    workflow.add_node("intent", run_intent_agent)
    workflow.add_node("retrieval", run_retrieval_agent)
    workflow.add_node("ontology", run_ontology_agent)
    workflow.add_node("knowledge_graph", run_knowledge_graph_agent)
    workflow.add_node("context_layer", run_context_layer_agent)
    workflow.add_node("planner", run_planning_agent)
    workflow.add_node("generator", run_generator_agent)
    workflow.add_node("validator", run_validator_agent)
    
    # QA Artifacts nodes
    workflow.add_node("tester", run_testing_agent)
    workflow.add_node("documentation", run_documentation_agent)
    
    # 2. Define edges (Directed state flow)
    workflow.set_entry_point("intent")
    
    workflow.add_edge("intent", "retrieval")
    workflow.add_edge("retrieval", "ontology")
    workflow.add_edge("ontology", "knowledge_graph")
    workflow.add_edge("knowledge_graph", "context_layer")
    workflow.add_edge("context_layer", "planner")
    workflow.add_edge("planner", "generator")
    workflow.add_edge("generator", "validator")
    
    # Conditional logic after validator
    workflow.add_conditional_edges(
        "validator",
        validation_router,
        {
            "tester_doc_branch": "tester",
            "generator": "generator"
        }
    )
    
    # Flow from tester/doc to finish
    workflow.add_edge("tester", "documentation")
    workflow.add_edge("documentation", END)
    
    # Compile graph
    app_graph = workflow.compile()
    logger.info("LangGraph workflow compiled successfully.")
    return app_graph

# Shared workflow runner instance
workflow_app = build_workflow()
