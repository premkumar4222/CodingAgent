import logging
import json
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.state import AgentState
from app.agents.generator.models import CodeResponse
from app.agents.generator.prompts import GENERATOR_SYSTEM_PROMPT
from app.utils.llm import get_llm

logger = logging.getLogger(__name__)

def run_generator_agent(state: AgentState) -> Dict[str, Any]:
    """Generates production-ready Python, Java, PySpark, and SQL code based on the execution plan."""
    logger.info("Executing Code Generation Agent...")
    
    llm = get_llm(
        provider=state.get("llm_provider"),
        model=state.get("llm_model"),
        api_key=state.get("api_key")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", GENERATOR_SYSTEM_PROMPT),
        ("human", "User Question: {query}\n\nPlan:\n{plan_json}\n\nUnified Context:\n{context_json}")
    ])
    
    plan_str = json.dumps(state.get("plan", []), indent=2)
    context_str = json.dumps(state.get("unified_context", {}), indent=2)
    
    structured_llm = llm.with_structured_output(CodeResponse)
    chain = prompt | structured_llm
    
    try:
        response = chain.invoke({
            "query": state["user_query"],
            "plan_json": plan_str,
            "context_json": context_str
        })
        
        # Populate result dict
        codes = {}
        if response.python:
            codes["python"] = response.python
        if response.java:
            codes["java"] = response.java
        if response.pyspark:
            codes["pyspark"] = response.pyspark
        if response.sql:
            codes["sql"] = response.sql
            
        logger.info(f"Code Generation complete. Generated languages: {list(codes.keys())}")
        return {
            "generated_code": codes
        }
    except Exception as e:
        logger.error(f"Code Generation Agent failed: {e}", exc_info=True)
        # Construct dynamic mock output if LLM fails (to prevent pipeline crash during tests)
        mock_codes = {}
        languages = state.get("unified_context", {}).get("target_languages", ["python", "sql"])
        
        if "python" in languages:
            mock_codes["python"] = f"# Fallback Python implementation\ndef transform_data(df):\n    # TODO: Implement full rule mapping\n    return df"
        if "sql" in languages:
            mock_codes["sql"] = f"-- Fallback SQL implementation\nSELECT * FROM raw_data;"
            
        return {
            "generated_code": mock_codes,
            "errors": [f"Code Generation Agent error: {str(e)}"]
        }
