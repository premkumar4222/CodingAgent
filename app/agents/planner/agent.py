import logging
import json
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.state import AgentState
from app.agents.planner.models import PlanResponse
from app.agents.planner.prompts import PLANNING_SYSTEM_PROMPT
from app.utils.llm import get_llm

logger = logging.getLogger(__name__)

def run_planning_agent(state: AgentState) -> Dict[str, Any]:
    """Generates a structured execution step breakdown for the transformation coding."""
    logger.info("Executing Planning Agent...")
    
    # Retrieve dynamic model
    llm = get_llm(
        provider=state.get("llm_provider"),
        model=state.get("llm_model"),
        api_key=state.get("api_key")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", PLANNING_SYSTEM_PROMPT),
        ("human", "User Question: {query}\n\nConsolidated Context:\n{context_json}")
    ])
    
    context_str = json.dumps(state.get("unified_context", {}), indent=2)
    
    structured_llm = llm.with_structured_output(PlanResponse)
    chain = prompt | structured_llm
    
    try:
        response = chain.invoke({
            "query": state["user_query"],
            "context_json": context_str
        })
        logger.info(f"Plan generated with {len(response.steps)} steps.")
        return {
            "plan": response.steps
        }
    except Exception as e:
        logger.error(f"Planning Agent failed: {e}", exc_info=True)
        # Fallback plan based on retrieved rules
        rules = state.get("unified_context", {}).get("mapping_rules", [])
        fallback_steps = []
        for idx, r in enumerate(rules, 1):
            fallback_steps.append(f"Step {idx}: Generate target field {r.get('target_field')} from raw field {r.get('source_field')} using rule: {r.get('transformation_logic')}")
        if not fallback_steps:
            fallback_steps = ["Step 1: Parse input query.", "Step 2: Generate mock pipeline matching source to target."]
        return {
            "plan": fallback_steps,
            "errors": [f"Planning Agent error: {str(e)}"]
        }
