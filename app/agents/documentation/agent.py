import logging
import json
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.state import AgentState
from app.agents.documentation.models import DocumentationResponse
from app.agents.documentation.prompts import DOCUMENTATION_SYSTEM_PROMPT
from app.utils.llm import get_llm

logger = logging.getLogger(__name__)

def run_documentation_agent(state: AgentState) -> Dict[str, Any]:
    """Generates technical pipeline specifications and data lineage summaries in markdown."""
    logger.info("Executing Documentation Agent...")
    
    llm = get_llm(
        provider=state.get("llm_provider"),
        model=state.get("llm_model"),
        api_key=state.get("api_key")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", DOCUMENTATION_SYSTEM_PROMPT),
        ("human", "Generated Code:\n{code_json}\n\nUnified Context:\n{context_json}")
    ])
    
    code_str = json.dumps(state.get("generated_code", {}), indent=2)
    context_str = json.dumps(state.get("unified_context", {}), indent=2)
    
    structured_llm = llm.with_structured_output(DocumentationResponse)
    chain = prompt | structured_llm
    
    try:
        response = chain.invoke({
            "code_json": code_str,
            "context_json": context_str
        })
        
        return {
            "documentation": {
                "technical_doc": response.technical_doc,
                "data_lineage": response.data_lineage
            }
        }
    except Exception as e:
        logger.error(f"Documentation Agent failed: {e}", exc_info=True)
        # Default simple markdown documentation
        fallback_doc = (
            "# Technical Specifications\n"
            "This document describes the source-to-target mappings for clinical studies.\n\n"
            "## Mappings Summary\n"
            "Refer to the original STTM spreadsheet for raw column definitions."
        )
        fallback_lineage = "```mermaid\ngraph TD;\n  RAW_DATA --> TARGET_DOMAIN\n```"
        return {
            "documentation": {
                "technical_doc": fallback_doc,
                "data_lineage": fallback_lineage
            },
            "errors": [f"Documentation Agent error: {str(e)}"]
        }
