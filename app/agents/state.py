from typing import TypedDict, Dict, Any, List, Optional

class AgentState(TypedDict):
    # User Input & Configurations
    user_query: str
    llm_provider: str
    llm_model: Optional[str]
    api_key: Optional[str]
    
    # Inferred details by Intent Agent
    intent: Dict[str, Any]
    
    # Collected raw items
    rag_context: List[Dict[str, Any]]
    ontology_context: List[Dict[str, Any]]
    graph_context: List[Dict[str, Any]]
    
    # Unified context consolidated by Context Agent
    unified_context: Dict[str, Any]
    
    # Execution plan broken down by Planner Agent
    plan: List[str]
    
    # Code generation outputs
    generated_code: Dict[str, str]  # Keys: python, java, pyspark, sql
    
    # Validation evaluations
    validation: Dict[str, Any]      # Keys: status (bool), issues (list), recommendations (list)
    
    # QA Artifacts
    unit_tests: Dict[str, str]      # Keys: pytest, junit
    documentation: Dict[str, str]   # Keys: technical_doc, data_lineage
    
    # Control variables
    errors: List[str]
    iteration_count: int
