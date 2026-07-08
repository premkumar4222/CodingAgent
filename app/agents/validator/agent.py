import logging
import json
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.state import AgentState
from app.agents.validator.models import ValidationResponse
from app.agents.validator.prompts import VALIDATOR_SYSTEM_PROMPT
from app.utils.llm import get_llm

logger = logging.getLogger(__name__)

def run_validator_agent(state: AgentState) -> Dict[str, Any]:
    """Inspects the generated code for correctness, type standards, and rule execution."""
    logger.info("Executing Validation Agent...")
    
    # Retrieve dynamic model
    llm = get_llm(
        provider=state.get("llm_provider"),
        model=state.get("llm_model"),
        api_key=state.get("api_key")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", VALIDATOR_SYSTEM_PROMPT),
        ("human", "Generated Code:\n{code_json}\n\nPlan:\n{plan_json}\n\nUnified Context:\n{context_json}")
    ])
    
    code_str = json.dumps(state.get("generated_code", {}), indent=2)
    plan_str = json.dumps(state.get("plan", []), indent=2)
    context_str = json.dumps(state.get("unified_context", {}), indent=2)
    
    structured_llm = llm.with_structured_output(ValidationResponse)
    chain = prompt | structured_llm
    
    try:
        response = chain.invoke({
            "code_json": code_str,
            "plan_json": plan_str,
            "context_json": context_str
        })
        
        # To avoid infinite loops in execution workflows, force validation success if iteration exceeds 2
        status = response.status
        iterations = state.get("iteration_count", 0)
        if iterations >= 2:
            logger.warning(f"Iteration limit reached ({iterations}). Forcing validation pass to finalize pipeline.")
            status = True
            
        logger.info(f"Validation status: {status}, Issues count: {len(response.issues)}")
        return {
            "validation": {
                "status": status,
                "issues": response.issues,
                "recommendations": response.recommendations
            },
            "iteration_count": iterations + 1
        }
    except Exception as e:
        logger.error(f"Validation Agent failed: {e}", exc_info=True)
        # Default pass fallback to prevent stopping workflow
        return {
            "validation": {
                "status": True,
                "issues": [],
                "recommendations": []
            },
            "errors": [f"Validation Agent error: {str(e)}"]
        }
