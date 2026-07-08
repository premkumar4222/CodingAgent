import logging
from typing import Dict, Any, List
# FastMCP imports from mcp SDK if available, else we mock it for standalone run compatibility
try:
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("STTM Repository Server")
except ImportError:
    # Fallback mock for environments without MCP SDK installed
    class FastMCP:
        def __init__(self, name):
            self.name = name
        def tool(self):
            return lambda func: func
    mcp = FastMCP("STTM Repository Server")

from app.database.db_service import SessionLocal, MappingRule

logger = logging.getLogger(__name__)

@mcp.tool()
def search_mapping(field_name: str) -> List[Dict[str, Any]]:
    """Search for STTM mappings matching a target field name or source field name."""
    db = SessionLocal()
    results = []
    try:
        rules = db.query(MappingRule).filter(
            (MappingRule.target_field.like(f"%{field_name}%")) | 
            (MappingRule.source_field.like(f"%{field_name}%"))
        ).all()
        for r in rules:
            results.append({
                "mapping_rule_id": r.mapping_rule_id,
                "source_dataset": r.source_dataset,
                "source_field": r.source_field,
                "target_domain": r.target_domain,
                "target_field": r.target_field,
                "transformation_logic": r.transformation_logic
            })
    except Exception as e:
        logger.error(f"MCP search_mapping failed: {e}")
    finally:
        db.close()
    return results

@mcp.tool()
def get_business_rule(rule_id: str) -> Dict[str, Any]:
    """Retrieve detailed clinical business rules and specifications for a mapping ID."""
    db = SessionLocal()
    result = {}
    try:
        r = db.query(MappingRule).filter(MappingRule.mapping_rule_id == rule_id).first()
        if r:
            result = {
                "mapping_rule_id": r.mapping_rule_id,
                "business_rules": r.business_rules,
                "controlled_terminology": r.controlled_terminology,
                "comments": r.comments
            }
    except Exception as e:
        logger.error(f"MCP get_business_rule failed: {e}")
    finally:
        db.close()
    return result

if __name__ == "__main__":
    # If run as stdio server
    try:
        mcp.run()
    except AttributeError:
        print("MCP running in local library emulation mode.")
