import logging
import json
from typing import Dict, Any
from langchain_core.prompts import ChatPromptTemplate
from app.agents.state import AgentState
from app.agents.tester.models import TestingResponse
from app.agents.tester.prompts import TESTER_SYSTEM_PROMPT
from app.utils.llm import get_llm

logger = logging.getLogger(__name__)

def run_testing_agent(state: AgentState) -> Dict[str, Any]:
    """Generates unit tests (pytest, JUnit) based on the generated code and mapping rules."""
    logger.info("Executing Testing Agent...")
    
    llm = get_llm(
        provider=state.get("llm_provider"),
        model=state.get("llm_model"),
        api_key=state.get("api_key")
    )
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", TESTER_SYSTEM_PROMPT),
        ("human", "Generated Code:\n{code_json}\n\nUnified Context:\n{context_json}")
    ])
    
    code_str = json.dumps(state.get("generated_code", {}), indent=2)
    context_str = json.dumps(state.get("unified_context", {}), indent=2)
    
    structured_llm = llm.with_structured_output(TestingResponse)
    chain = prompt | structured_llm
    
    try:
        response = chain.invoke({
            "code_json": code_str,
            "context_json": context_str
        })
        
        tests = {}
        if response.pytest:
            tests["pytest"] = response.pytest
        if response.junit:
            tests["junit"] = response.junit
            
        logger.info(f"Testing Agent output generated. Test suites: {list(tests.keys())}")
        return {
            "unit_tests": tests
        }
    except Exception as e:
        logger.error(f"Testing Agent failed: {e}", exc_info=True)
        # Fallback basic test scripts
        fallback_tests = {}
        languages = state.get("unified_context", {}).get("target_languages", [])
        if "python" in languages or "pyspark" in languages:
            fallback_tests["pytest"] = "def test_placeholder():\n    assert True"
        if "java" in languages:
            fallback_tests["junit"] = "import org.junit.jupiter.api.Test;\nimport static org.junit.jupiter.api.Assertions.assertTrue;\n\npublic class PlaceholderTest {\n    @Test\n    public void test() {\n        assertTrue(true);\n    }\n}"
        return {
            "unit_tests": fallback_tests,
            "errors": [f"Testing Agent error: {str(e)}"]
        }
