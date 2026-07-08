import logging
from typing import List, Dict, Any, Set
from neo4j import GraphDatabase
from app.config.config import settings

logger = logging.getLogger(__name__)

class InMemoryGraph:
    """Mock/Fallback Graph Repository to ensure out-of-the-box local operation."""
    def __init__(self):
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: List[Dict[str, Any]] = []

    def create_node(self, label: str, node_id: str, properties: Dict[str, Any]):
        key = f"{label}:{node_id}"
        self.nodes[key] = {
            "label": label,
            "id": node_id,
            "properties": properties
        }
        logger.debug(f"[InMemoryGraph] Created node {key}")

    def create_relationship(self, from_label: str, from_id: str, rel_type: str, to_label: str, to_id: str, properties: Dict[str, Any] = None):
        edge = {
            "from": f"{from_label}:{from_id}",
            "from_id": from_id,
            "from_label": from_label,
            "to": f"{to_label}:{to_id}",
            "to_id": to_id,
            "to_label": to_label,
            "type": rel_type,
            "properties": properties or {}
        }
        if edge not in self.edges:
            self.edges.append(edge)
            logger.debug(f"[InMemoryGraph] Created edge {from_id} -[{rel_type}]-> {to_id}")

    def get_lineage(self, field_name: str) -> List[Dict[str, Any]]:
        """Returns direct and transitive connections for a field name."""
        results = []
        visited = set()
        
        # Helper DFS for graph traversal
        def traverse(node_key: str, depth: int):
            if node_key in visited or depth > 3:
                return
            visited.add(node_key)
            
            # Find outgoing edges
            for edge in self.edges:
                if edge["from"] == node_key:
                    results.append(edge)
                    traverse(edge["to"], depth + 1)
                # Find incoming edges
                elif edge["to"] == node_key:
                    results.append(edge)
                    traverse(edge["from"], depth + 1)

        # Match any node that contains the field_name (case-insensitive)
        for key, node in self.nodes.items():
            if field_name.lower() in node["id"].lower():
                traverse(key, 0)
                
        return results

class GraphService:
    def __init__(self):
        self.driver = None
        self.in_mem_fallback = None
        
        # Attempt Neo4j connection
        try:
            logger.info(f"Connecting to Neo4j database at {settings.NEO4J_URI}...")
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI, 
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            # Verify connectivity
            self.driver.verify_connectivity()
            logger.info("Successfully connected to Neo4j Knowledge Graph database.")
        except Exception as e:
            logger.warning(f"Neo4j connection failed: {e}. Falling back to in-memory Graph Repository.")
            self.driver = None
            self.in_mem_fallback = InMemoryGraph()

    def close(self):
        if self.driver:
            self.driver.close()

    def create_mapping_nodes(self, row: Dict[str, Any]):
        """Creates dataset, field, transformation nodes and linking relationships."""
        mapping_id = row.get("mapping_rule_id")
        src_ds = row.get("source_dataset")
        src_fld = row.get("source_field")
        tgt_dom = row.get("target_domain")
        tgt_fld = row.get("target_field")
        rule = row.get("business_rules")
        sql = row.get("sql_snippet")

        if self.driver:
            # Cypher transactions to create graph structures
            with self.driver.session() as session:
                session.execute_write(self._cypher_create_mapping, row)
        else:
            # Fallback
            # Source Dataset -> Source Field
            if src_ds and src_ds != "N/A":
                self.in_mem_fallback.create_node("Dataset", src_ds, {"type": "source", "system": row.get("source_system")})
                
                # Split fields in case of multi-field combinations (e.g. STUDY_ID; SITE_ID; SUBJ_ID)
                for fld in [f.strip() for f in str(src_fld).split(";") if f.strip()]:
                    self.in_mem_fallback.create_node("Field", f"{src_ds}.{fld}", {"name": fld})
                    self.in_mem_fallback.create_relationship("Dataset", src_ds, "USES", "Field", f"{src_ds}.{fld}")
                    
                    # Source Field -> Target Field
                    if tgt_dom and tgt_fld:
                        self.in_mem_fallback.create_node("Dataset", tgt_dom, {"type": "target", "standard": row.get("target_standard")})
                        self.in_mem_fallback.create_node("Field", f"{tgt_dom}.{tgt_fld}", {"name": tgt_fld})
                        self.in_mem_fallback.create_relationship("Field", f"{src_ds}.{fld}", "MAPS_TO", "Field", f"{tgt_dom}.{tgt_fld}", {"rule_id": mapping_id})
                        self.in_mem_fallback.create_relationship("Dataset", tgt_dom, "USES", "Field", f"{tgt_dom}.{tgt_fld}")
            
            # Target Domain & Variable creation if direct raw dataset is not present (Hardcoded)
            elif tgt_dom and tgt_fld:
                self.in_mem_fallback.create_node("Dataset", tgt_dom, {"type": "target", "standard": row.get("target_standard")})
                self.in_mem_fallback.create_node("Field", f"{tgt_dom}.{tgt_fld}", {"name": tgt_fld})
                self.in_mem_fallback.create_relationship("Dataset", tgt_dom, "USES", "Field", f"{tgt_dom}.{tgt_fld}")

            # Business rule/Transformation node
            if rule and rule != "N/A":
                self.in_mem_fallback.create_node("BusinessRule", mapping_id, {"description": rule, "sql": sql})
                if tgt_fld and tgt_dom:
                    self.in_mem_fallback.create_relationship("BusinessRule", mapping_id, "GENERATES", "Field", f"{tgt_dom}.{tgt_fld}")

    @staticmethod
    def _cypher_create_mapping(tx, row):
        # Cypher parameterized query representing clinical pipeline entities
        query = """
        MERGE (td:Dataset {id: $target_domain})
        ON CREATE SET td.type = 'target', td.standard = $target_standard
        
        MERGE (tf:Field {id: $target_domain + '.' + $target_field})
        ON CREATE SET tf.name = $target_field
        
        MERGE (td)-[:USES]->(tf)
        
        // Handle source dataset and source fields
        FOREACH (dummy IN CASE WHEN $source_dataset <> 'N/A' THEN [1] ELSE [] END |
            MERGE (sd:Dataset {id: $source_dataset})
            ON CREATE SET sd.type = 'source', sd.system = $source_system
            MERGE (sf:Field {id: $source_dataset + '.' + $source_field})
            ON CREATE SET sf.name = $source_field
            MERGE (sd)-[:USES]->(sf)
            MERGE (sf)-[:MAPS_TO {rule_id: $mapping_rule_id}]->(tf)
        )
        
        // Handle business rule/transformation
        FOREACH (dummy IN CASE WHEN $business_rules <> 'N/A' THEN [1] ELSE [] END |
            MERGE (br:BusinessRule {id: $mapping_rule_id})
            ON CREATE SET br.description = $business_rules, br.sql = $sql_snippet
            MERGE (br)-[:GENERATES]->(tf)
        )
        """
        tx.run(query, 
               target_domain=row.get("target_domain"),
               target_field=row.get("target_field"),
               target_standard=row.get("target_standard"),
               source_dataset=row.get("source_dataset"),
               source_field=row.get("source_field"),
               source_system=row.get("source_system"),
               mapping_rule_id=row.get("mapping_rule_id"),
               business_rules=row.get("business_rules"),
               sql_snippet=row.get("sql_snippet")
        )

    def query_lineage(self, field_name: str) -> List[Dict[str, Any]]:
        """Find links relating to the field name (source or target)."""
        if not self.driver:
            return self.in_mem_fallback.get_lineage(field_name)

        query = """
        MATCH (n) WHERE n.id CONTAINS $field_name
        MATCH (n)-[r]-(m)
        RETURN labels(n) as from_labels, n.id as from_id, type(r) as type, labels(m) as to_labels, m.id as to_id
        LIMIT 50
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, field_name=field_name)
                lineage = []
                for record in result:
                    lineage.append({
                        "from_label": record["from_labels"][0] if record["from_labels"] else "Node",
                        "from_id": record["from_id"],
                        "type": record["type"],
                        "to_label": record["to_labels"][0] if record["to_labels"] else "Node",
                        "to_id": record["to_id"]
                    })
                return lineage
        except Exception as e:
            logger.error(f"Error querying Neo4j lineage: {e}")
            return []

# Singleton instance
graph_service = GraphService()
