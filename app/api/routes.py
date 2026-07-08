import logging
import os
import shutil
from fastapi import APIRouter, UploadFile, File, Depends, Query as FastAPIQuery, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from pydantic import BaseModel

from app.database.db_service import get_db, init_db
from app.utils.parsers import parse_sttm_file
from app.agents.workflow import workflow_app
from app.services.graph_service import graph_service
from app.mcp import sttm_server, sql_server, git_server, knowledge_server

logger = logging.getLogger(__name__)
router = APIRouter()

# Pydantic Schemas for requests
class QueryRequest(BaseModel):
    query: str
    llm_provider: Optional[str] = None
    llm_model: Optional[str] = None
    api_key: Optional[str] = None

class ToolExecuteRequest(BaseModel):
    server_name: str
    tool_name: str
    arguments: Dict[str, Any]

@router.post("/ingest")
async def ingest_file(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Uploads and ingests an STTM Excel, CSV, PDF, or Word document into all data stores."""
    # Ensure temporary upload directory exists
    upload_dir = "/tmp/uploads"
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
        
    temp_path = os.path.join(upload_dir, file.filename)
    
    # Save uploaded file
    with open(temp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
        
    try:
        # Run standard parsing ingestion pipeline
        result = parse_sttm_file(temp_path, db)
        if result["status"] == "SUCCESS":
            return {
                "message": "File parsed and synchronized to VectorDB, Neo4j Graph, and RDFLib Ontology successfully.",
                "job_id": result["job_id"],
                "records_count": result["records_count"]
            }
        else:
            raise HTTPException(status_code=500, detail=f"Ingestion failed: {result.get('error')}")
    finally:
        # Clean up temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)

@router.post("/query")
async def run_query(request: QueryRequest):
    """Executes the multi-agent LangGraph pipeline on the clinical transformation query."""
    logger.info(f"Received query request: '{request.query}' with LLM provider: {request.llm_provider}")
    
    # Construct start state
    initial_state = {
        "user_query": request.query,
        "llm_provider": request.llm_provider or "openai",
        "llm_model": request.llm_model,
        "api_key": request.api_key,
        "intent": {},
        "rag_context": [],
        "ontology_context": [],
        "graph_context": [],
        "unified_context": {},
        "plan": [],
        "generated_code": {},
        "validation": {},
        "unit_tests": {},
        "documentation": {},
        "errors": [],
        "iteration_count": 0
    }
    
    try:
        # Run LangGraph pipeline
        final_state = workflow_app.invoke(initial_state)
        
        # Format response payload
        return {
            "query": final_state.get("user_query"),
            "intent": final_state.get("intent"),
            "plan": final_state.get("plan"),
            "generated_code": final_state.get("generated_code"),
            "unit_tests": final_state.get("unit_tests"),
            "documentation": final_state.get("documentation"),
            "validation": final_state.get("validation"),
            "errors": final_state.get("errors")
        }
    except Exception as e:
        logger.error(f"Failed to execute multi-agent workflow: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Multi-agent workflow execution error: {str(e)}")

@router.get("/lineage")
async def get_lineage(field: str = FastAPIQuery(..., description="The name of the variable to search, e.g. 'USUBJID'")):
    """Retrieves metadata relationships and dependencies from Neo4j/In-Memory graph."""
    links = graph_service.query_lineage(field)
    return {
        "variable": field,
        "nodes_and_edges": links
    }

@router.get("/mcp/tools")
async def list_mcp_tools():
    """Lists registered tools and parameter schemas exposed by the dynamic MCP servers."""
    return {
        "servers": {
            "sttm_repository": ["search_mapping", "get_business_rule"],
            "sql_metadata": ["describe_table", "list_columns", "get_sql"],
            "git_repository": ["search_previous_code"],
            "knowledge_lineage": ["get_lineage"]
        }
    }

@router.post("/mcp/tool/execute")
async def execute_mcp_tool(request: ToolExecuteRequest):
    """Executes a tool on the specified MCP server and returns the results."""
    srv = request.server_name.lower()
    tool = request.tool_name.lower()
    args = request.arguments
    
    try:
        if srv == "sttm_repository":
            if tool == "search_mapping":
                return sttm_server.search_mapping(args.get("field_name", ""))
            elif tool == "get_business_rule":
                return sttm_server.get_business_rule(args.get("rule_id", ""))
                
        elif srv == "sql_metadata":
            if tool == "describe_table":
                return sql_server.describe_table(args.get("table_name", ""))
            elif tool == "list_columns":
                return sql_server.list_columns(args.get("table_name", ""))
            elif tool == "get_sql":
                return sql_server.get_sql(args.get("rule_id", ""))
                
        elif srv == "git_repository":
            if tool == "search_previous_code":
                return git_server.search_previous_code(args.get("query", ""))
                
        elif srv == "knowledge_lineage":
            if tool == "get_lineage":
                return knowledge_server.get_lineage(args.get("field_name", ""))
                
        raise HTTPException(status_code=404, detail=f"Tool {tool} on server {srv} not found.")
    except Exception as e:
        logger.error(f"Error executing MCP tool {tool}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
