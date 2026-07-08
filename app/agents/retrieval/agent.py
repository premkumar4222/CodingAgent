import logging
from typing import Dict, Any, List
from app.agents.state import AgentState
from app.services.vector_service import vector_service
from app.database.db_service import SessionLocal, MappingRule

logger = logging.getLogger(__name__)

def run_retrieval_agent(state: AgentState) -> Dict[str, Any]:
    """Performs hybrid lookup over relational database rules and vector store embeddings."""
    logger.info("Executing Retrieval Agent...")
    
    query = state["user_query"]
    intent_data = state.get("intent", {})
    domains = intent_data.get("target_domains", [])
    fields = intent_data.get("target_fields", [])
    entities = intent_data.get("entities", {})
    
    # Check for specific Rule ID in entities
    rule_ids = []
    for k, v in entities.items():
        if "sttm" in str(v).lower() or "rule" in str(k).lower():
            rule_ids.append(str(v).strip())
            
    retrieved_rules = {}  # Map rule_id -> dict to avoid duplicates

    # 1. Database Relational Lookup
    db = SessionLocal()
    try:
        # Search by specific Rule ID
        if rule_ids:
            db_rules = db.query(MappingRule).filter(MappingRule.mapping_rule_id.in_(rule_ids)).all()
            for r in db_rules:
                retrieved_rules[r.mapping_rule_id] = _db_rule_to_dict(r, source="db_rule_id")

        # Search by target domains
        if domains:
            db_rules = db.query(MappingRule).filter(MappingRule.target_domain.in_(domains)).all()
            for r in db_rules:
                retrieved_rules[r.mapping_rule_id] = _db_rule_to_dict(r, source="db_domain")
                
        # Search by target fields
        if fields:
            db_rules = db.query(MappingRule).filter(MappingRule.target_field.in_(fields)).all()
            for r in db_rules:
                retrieved_rules[r.mapping_rule_id] = _db_rule_to_dict(r, source="db_field")
    except Exception as e:
        logger.error(f"Relational lookup failed: {e}")
    finally:
        db.close()

    # 2. Semantic Vector Search
    # Filter vector search by domain if unique domain is identified
    filter_domain = domains[0] if len(domains) == 1 else None
    vector_results = vector_service.search_mappings(query, top_k=5, filter_domain=filter_domain)
    
    for hit in vector_results:
        rid = hit.get("mapping_rule_id")
        if rid and rid not in retrieved_rules:
            # Re-fetch full details from DB or construct from payload
            retrieved_rules[rid] = {
                "mapping_rule_id": rid,
                "source_system": hit.get("source_system", "N/A"),
                "source_dataset": hit.get("source_dataset", "N/A"),
                "source_field": hit.get("source_field", "N/A"),
                "target_domain": hit.get("target_domain", "N/A"),
                "target_field": hit.get("target_field", "N/A"),
                "transformation_logic": hit.get("transformation_logic", "N/A"),
                "business_rules": hit.get("business_rules", "N/A"),
                "sql_snippet": hit.get("sql_snippet", "N/A"),
                "comments": hit.get("comments", "N/A"),
                "retrieval_score": hit.get("score", 0.0),
                "source_type": "vector_search"
            }
        elif rid in retrieved_rules:
            # Update score
            retrieved_rules[rid]["retrieval_score"] = hit.get("score", 0.9)
            retrieved_rules[rid]["source_type"] = "hybrid_match"

    logger.info(f"Retrieval Agent fetched {len(retrieved_rules)} unique mapping rules.")
    return {
        "rag_context": list(retrieved_rules.values())
    }

def _db_rule_to_dict(r: MappingRule, source: str) -> Dict[str, Any]:
    return {
        "mapping_rule_id": r.mapping_rule_id,
        "source_system": r.source_system,
        "source_dataset": r.source_dataset,
        "source_field": r.source_field,
        "source_data_type": r.source_data_type,
        "target_standard": r.target_standard,
        "target_domain": r.target_domain,
        "target_field": r.target_field,
        "target_data_type": r.target_data_type,
        "controlled_terminology": r.controlled_terminology,
        "transformation_logic": r.transformation_logic,
        "business_rules": r.business_rules,
        "sql_snippet": r.sql_snippet,
        "comments": r.comments,
        "retrieval_score": 1.0,
        "source_type": source
    }
