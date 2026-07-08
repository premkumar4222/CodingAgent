import logging
from typing import Dict, Any, List
try:
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("Knowledge Lineage Server")
except ImportError:
    class FastMCP:
        def __init__(self, name):
            self.name = name
        def tool(self):
            return lambda func: func
    mcp = FastMCP("Knowledge Lineage Server")

from app.services.graph_service import graph_service

logger = logging.getLogger(__name__)

@mcp.tool()
def get_lineage(field_name: str) -> List[Dict[str, Any]]:
    """Query data lineage mapping links for a source/target variable to verify dependencies."""
    logger.info(f"Querying graph lineage for term: {field_name}")
    return graph_service.query_lineage(field_name)

if __name__ == "__main__":
    try:
        mcp.run()
    except AttributeError:
        pass
