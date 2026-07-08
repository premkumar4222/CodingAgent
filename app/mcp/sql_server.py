import logging
from typing import Dict, Any, List
try:
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("SQL Metadata Server")
except ImportError:
    class FastMCP:
        def __init__(self, name):
            self.name = name
        def tool(self):
            return lambda func: func
    mcp = FastMCP("SQL Metadata Server")

from app.database.db_service import SessionLocal, MappingRule

logger = logging.getLogger(__name__)

# Sample Mock Target Database schemas
SCHEMAS = {
    "DM": [
        {"column": "STUDYID", "type": "VARCHAR(50)", "nullable": False, "key": "PRIMARY"},
        {"column": "DOMAIN", "type": "VARCHAR(2)", "nullable": False},
        {"column": "USUBJID", "type": "VARCHAR(100)", "nullable": False, "key": "PRIMARY"},
        {"column": "SUBJID", "type": "VARCHAR(20)", "nullable": False},
        {"column": "RFSTDTC", "type": "VARCHAR(20)", "nullable": True},
        {"column": "RFENDTC", "type": "VARCHAR(20)", "nullable": True},
        {"column": "BRTHDTC", "type": "VARCHAR(20)", "nullable": True},
        {"column": "AGE", "type": "INTEGER", "nullable": True},
        {"column": "AGEU", "type": "VARCHAR(10)", "nullable": True},
        {"column": "SEX", "type": "VARCHAR(1)", "nullable": False},
        {"column": "RACE", "type": "VARCHAR(100)", "nullable": True},
        {"column": "ETHNIC", "type": "VARCHAR(100)", "nullable": True},
        {"column": "COUNTRY", "type": "VARCHAR(3)", "nullable": True}
    ],
    "AE": [
        {"column": "STUDYID", "type": "VARCHAR(50)", "nullable": False},
        {"column": "DOMAIN", "type": "VARCHAR(2)", "nullable": False},
        {"column": "USUBJID", "type": "VARCHAR(100)", "nullable": False},
        {"column": "AESEQ", "type": "INTEGER", "nullable": False},
        {"column": "AETERM", "type": "VARCHAR(200)", "nullable": False},
        {"column": "AEDECOD", "type": "VARCHAR(200)", "nullable": True},
        {"column": "AEBODSYS", "type": "VARCHAR(200)", "nullable": True},
        {"column": "AESTDTC", "type": "VARCHAR(20)", "nullable": True},
        {"column": "AEENDTC", "type": "VARCHAR(20)", "nullable": True},
        {"column": "AESEV", "type": "VARCHAR(10)", "nullable": True},
        {"column": "AESER", "type": "VARCHAR(1)", "nullable": True},
        {"column": "AEREL", "type": "VARCHAR(20)", "nullable": True},
        {"column": "AEOUT", "type": "VARCHAR(30)", "nullable": True}
    ],
    "LB": [
        {"column": "STUDYID", "type": "VARCHAR(50)", "nullable": False},
        {"column": "DOMAIN", "type": "VARCHAR(2)", "nullable": False},
        {"column": "USUBJID", "type": "VARCHAR(100)", "nullable": False},
        {"column": "LBSEQ", "type": "INTEGER", "nullable": False},
        {"column": "LBTESTCD", "type": "VARCHAR(10)", "nullable": False},
        {"column": "LBTEST", "type": "VARCHAR(100)", "nullable": False},
        {"column": "LBCAT", "type": "VARCHAR(50)", "nullable": True},
        {"column": "LBORRES", "type": "VARCHAR(50)", "nullable": True},
        {"column": "LBSTRESN", "type": "NUMERIC(10,2)", "nullable": True},
        {"column": "LBORRESU", "type": "VARCHAR(15)", "nullable": True},
        {"column": "LBDTC", "type": "VARCHAR(20)", "nullable": True},
        {"column": "LBREFLO", "type": "VARCHAR(20)", "nullable": True},
        {"column": "LBREFHI", "type": "VARCHAR(20)", "nullable": True}
    ]
}

@mcp.tool()
def describe_table(table_name: str) -> List[Dict[str, Any]]:
    """Describe target schema properties, data types, and primary keys for study tables (e.g. DM, AE, LB)."""
    return SCHEMAS.get(table_name.upper(), [{"error": f"Table schema for {table_name} not found."}])

@mcp.tool()
def list_columns(table_name: str) -> List[str]:
    """Retrieve column names list for a database table."""
    schema = SCHEMAS.get(table_name.upper(), [])
    return [col["column"] for col in schema]

@mcp.tool()
def get_sql(rule_id: str) -> str:
    """Fetch raw SQL snippet matching the mapping rule ID."""
    db = SessionLocal()
    sql_snippet = "N/A"
    try:
        r = db.query(MappingRule).filter(MappingRule.mapping_rule_id == rule_id).first()
        if r:
            sql_snippet = r.sql_snippet
    except Exception as e:
        logger.error(f"MCP get_sql failed: {e}")
    finally:
        db.close()
    return sql_snippet

if __name__ == "__main__":
    try:
        mcp.run()
    except AttributeError:
        pass
