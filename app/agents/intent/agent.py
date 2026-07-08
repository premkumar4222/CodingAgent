import logging
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.state import AgentState
from app.agents.intent.models import IntentResponse
from app.agents.intent.prompts import INTENT_SYSTEM_PROMPT
from app.utils.llm import get_llm

logger = logging.getLogger(__name__)

def run_intent_agent(state: AgentState) -> Dict[str, Any]:
    """Analyzes the user request and classifies the intent and entity parameters."""
    logger.info("Executing Intent Agent...")
    
    # Instantiate routed model dynamically
    llm = get_llm(
        provider=state.get("llm_provider"),
        model=state.get("llm_model"),
        api_key=state.get("api_key")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", INTENT_SYSTEM_PROMPT),
        ("human", "User Question: {query}")
    ])
    
    # Chain with structured output
    structured_llm = llm.with_structured_output(IntentResponse)
    chain = prompt | structured_llm
    
    try:
        response = chain.invoke({"query": state["user_query"]})
        logger.info(f"Intent classified: {response.intent_type}, Domains: {response.target_domains}, Fields: {response.target_fields}")
        return {
            "intent": response.model_dump()
        }
    except Exception as e:
        logger.error(f"Intent Agent failed: {e}", exc_info=True)
        # Fallback response in case of schema generation errors
        fallback = {
            "intent_type": "code_generation" if "generate" in state["user_query"].lower() else "explanation",
            "target_domains": ["DM"] if "dm" in state["user_query"].lower() else [],
            "target_fields": [],
            "entities": {}
        }
        return {
            "intent": fallback,
            "errors": [f"Intent Agent error: {str(e)}"]
        }
