import logging
from typing import Dict, Any, List
from app.agents.state import AgentState

logger = logging.getLogger(__name__)

# Standard Enterprise coding guidelines
ENTERPRISE_CODING_STANDARDS = {
    "python": {
        "version": "3.12+",
        "naming": "snake_case for variables/functions, PascalCase for classes",
        "documentation": "Google style docstrings, clear parameter type annotations",
        "logging": "Use logging module, trace entry and exit of functions",
        "error_handling": "Always wrap transformations in try-except, raise custom exceptions on data format errors"
    },
    "java": {
        "version": "Java 17+",
        "naming": "camelCase for variables/methods, PascalCase for classes",
        "documentation": "Standard Javadoc for public API methods",
        "patterns": "Use Builder pattern for complex POJO creations, define schemas as static constants",
        "logging": "Use SLF4J Logger, log input parameters at DEBUG level"
    },
    "pyspark": {
        "version": "3.x",
        "naming": "snake_case, standard Spark DataFrame API syntax",
        "patterns": "Prefer built-in functions from pyspark.sql.functions over raw SQL strings or UDFs for performance",
        "logging": "Propagate errors to log4j, include dataframe schema printouts during initialization"
    },
    "sql": {
        "standard": "ANSI SQL",
        "naming": "UPPERCASE keywords, snake_case table/column aliases",
        "patterns": "Use CTEs (WITH blocks) instead of subqueries for complex multi-join expressions"
    }
}

def run_context_layer_agent(state: AgentState) -> Dict[str, Any]:
    """Consolidates RAG documents, RDF ontology classifications, Neo4j graph lineages,
    and coding standards into a unified context layer."""
    logger.info("Executing Context Layer Agent...")
    
    rag = state.get("rag_context", [])
    ont = state.get("ontology_context", [])
    graph = state.get("graph_context", [])
    query = state.get("user_query", "").lower()
    
    # Infer target languages requested based on intent/query terms
    target_languages = []
    if "python" in query:
        target_languages.append("python")
    if "java" in query:
        target_languages.append("java")
    if "pyspark" in query or "spark" in query:
        target_languages.append("pyspark")
    if "sql" in query:
        target_languages.append("sql")
        
    # If no specific language is detected, generate all as standard suite
    if not target_languages:
        target_languages = ["python", "java", "pyspark", "sql"]

    # Build Consolidated Context Object
    unified_context = {
        "mapping_rules": rag,
        "ontology_facts": ont,
        "lineage_links": graph,
        "coding_standards": {lang: ENTERPRISE_CODING_STANDARDS[lang] for lang in target_languages if lang in ENTERPRISE_CODING_STANDARDS},
        "target_languages": target_languages
    }

    logger.info(f"Consolidated Context created with {len(rag)} mapping rules and target languages: {target_languages}")
    return {
        "unified_context": unified_context
    }
