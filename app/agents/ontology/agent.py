import logging
from typing import Dict, Any, List
from app.agents.state import AgentState
from app.services.ontology_service import ontology_service

logger = logging.getLogger(__name__)

def run_ontology_agent(state: AgentState) -> Dict[str, Any]:
    """Retrieves business vocabulary and classification context from RDFLib Ontology."""
    logger.info("Executing Ontology Agent...")
    
    intent_data = state.get("intent", {})
    fields = intent_data.get("target_fields", [])
    domains = intent_data.get("target_domains", [])
    
    ontology_context = []
    
    # Query concepts for fields
    for field in fields:
        concepts = ontology_service.get_ontology_concept(field)
        for c in concepts:
            ontology_context.append({
                "term": field,
                "rdf_uri": c.get("concept"),
                "label": c.get("label"),
                "domain_class": c.get("domain"),
                "domain_label": c.get("domainLabel"),
                "relation_type": "FieldClassification"
            })
            
    # Query concepts for domains directly
    for domain in domains:
        concepts = ontology_service.get_ontology_concept(domain)
        for c in concepts:
            ontology_context.append({
                "term": domain,
                "rdf_uri": c.get("concept"),
                "label": c.get("label"),
                "domain_class": c.get("domain"),
                "domain_label": c.get("domainLabel"),
                "relation_type": "DomainClassification"
            })

    # If empty, add a default fallback rule representation in ontology format
    if not ontology_context:
        logger.debug("No semantic concepts found in Ontology. Injecting fallback.")
        ontology_context.append({
            "term": "GeneralMapping",
            "label": "Generic clinical dataset translation entity",
            "relation_type": "Default"
        })

    logger.info(f"Ontology Agent resolved {len(ontology_context)} semantic facts.")
    return {
        "ontology_context": ontology_context
    }
