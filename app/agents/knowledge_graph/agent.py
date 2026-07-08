import logging
from typing import Dict, Any, List
from app.agents.state import AgentState
from app.services.graph_service import graph_service

logger = logging.getLogger(__name__)

def run_knowledge_graph_agent(state: AgentState) -> Dict[str, Any]:
    """Traverses Neo4j/In-Memory lineage edges to identify dependencies and mappings."""
    logger.info("Executing Knowledge Graph Agent...")
    
    intent_data = state.get("intent", {})
    fields = intent_data.get("target_fields", [])
    domains = intent_data.get("target_domains", [])
    
    graph_context = []
    visited_edges = set()
    
    # Query lineage for target fields
    for field in fields:
        lineage = graph_service.query_lineage(field)
        for link in lineage:
            edge_key = f"{link['from_id']}-{link['type']}-{link['to_id']}"
            if edge_key not in visited_edges:
                visited_edges.add(edge_key)
                graph_context.append(link)
                
    # Query lineage for target domains directly
    for domain in domains:
        lineage = graph_service.query_lineage(domain)
        for link in lineage:
            edge_key = f"{link['from_id']}-{link['type']}-{link['to_id']}"
            if edge_key not in visited_edges:
                visited_edges.add(edge_key)
                graph_context.append(link)

    # In case of empty results, provide a basic standard connection lineage
    if not graph_context:
        logger.debug("No lineage relationships found. Injecting fallback template.")
        # Simulating that raw fields map to target domains
        for domain in domains:
            graph_context.append({
                "from_label": "Dataset",
                "from_id": f"RAW_{domain}",
                "type": "MAPS_TO",
                "to_label": "Dataset",
                "to_id": domain
            })

    logger.info(f"Knowledge Graph Agent resolved {len(graph_context)} lineage connections.")
    return {
        "graph_context": graph_context
    }
