import csv
import logging
import os
from typing import List, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session

from app.database.db_service import MappingRule, IngestionJob
from app.services.vector_service import vector_service
from app.services.graph_service import graph_service
from app.services.ontology_service import ontology_service

logger = logging.getLogger(__name__)

def parse_sttm_file(file_path: str, db: Session) -> Dict[str, Any]:
    """Inferred format parser routing Excel, CSV, Word, and PDF files."""
    filename = os.path.basename(file_path)
    logger.info(f"Starting ingestion process for file: {filename}")
    
    # Initialize DB Ingestion Job record
    job = IngestionJob(filename=filename, status="PROCESSING")
    db.add(job)
    db.commit()
    db.refresh(job)
    
    parsed_records = []
    
    try:
        ext = os.path.splitext(filename)[1].lower()
        if ext == '.csv':
            parsed_records = _parse_csv(file_path)
        elif ext in ['.xlsx', '.xls']:
            parsed_records = _parse_excel(file_path)
        elif ext in ['.docx', '.doc']:
            parsed_records = _parse_docx(file_path)
        elif ext == '.pdf':
            parsed_records = _parse_pdf(file_path)
        else:
            raise ValueError(f"Unsupported file format extension: {ext}")
            
        logger.info(f"Successfully parsed {len(parsed_records)} rows from {filename}")
        
        # Load and synchronize records into systems
        _sync_records_to_datastores(parsed_records, job.id, db)
        
        # Finalize job status
        job.status = "COMPLETED"
        job.completed_at = datetime.utcnow()
        db.commit()
        return {"status": "SUCCESS", "job_id": job.id, "records_count": len(parsed_records)}
        
    except Exception as e:
        logger.error(f"Error executing ingestion pipeline for {filename}: {e}", exc_info=True)
        job.status = "FAILED"
        job.error_message = str(e)
        job.completed_at = datetime.utcnow()
        db.commit()
        return {"status": "FAILED", "error": str(e)}

def _parse_csv(file_path: str) -> List[Dict[str, Any]]:
    records = []
    with open(file_path, mode='r', encoding='utf-8') as f:
        # Detect delimiter dynamically or fall back to comma
        sample = f.read(2048)
        f.seek(0)
        dialect = csv.excel
        if sample:
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=',\t;')
            except Exception:
                pass
        
        reader = csv.DictReader(f, dialect=dialect)
        for row in reader:
            # Normalize keys to match MappingRule columns (case insensitive, convert spaces to underscores)
            norm_row = {}
            for k, v in row.items():
                if k:
                    norm_key = k.strip().lower().replace(" ", "_")
                    norm_row[norm_key] = v.strip() if v else "N/A"
            records.append(norm_row)
    return records

def _parse_excel(file_path: str) -> List[Dict[str, Any]]:
    import openpyxl
    records = []
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb.active
    
    # Read headers
    headers = []
    for cell in ws[1]:  # Header is in first row
        headers.append(cell.value.strip().lower().replace(" ", "_") if cell.value else "")
        
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not any(row):  # Skip empty rows
            continue
        row_dict = {}
        for idx, val in enumerate(row):
            if idx < len(headers) and headers[idx]:
                row_dict[headers[idx]] = str(val).strip() if val is not None else "N/A"
        records.append(row_dict)
    return records

def _parse_docx(file_path: str) -> List[Dict[str, Any]]:
    import docx
    records = []
    doc = docx.Document(file_path)
    
    # Iterate through tables in the word document
    for table in doc.tables:
        # Assume first row represents headers
        headers = []
        for cell in table.rows[0].cells:
            headers.append(cell.text.strip().lower().replace(" ", "_"))
            
        for row in table.rows[1:]:
            row_dict = {}
            cells_text = [c.text.strip() for c in row.cells]
            if not any(cells_text):
                continue
            for idx, text in enumerate(cells_text):
                if idx < len(headers) and headers[idx]:
                    row_dict[headers[idx]] = text if text else "N/A"
            records.append(row_dict)
    return records

def _parse_pdf(file_path: str) -> List[Dict[str, Any]]:
    import pypdf
    logger.info("Parsing PDF file. Note: PDF tables require text processing and heuristics.")
    records = []
    reader = pypdf.PdfReader(file_path)
    
    full_text = ""
    for page in reader.pages:
        full_text += page.extract_text() + "\n"
        
    # Standard fallback: Process line by line matching standard column headers
    # In clinical production, specialized PDF table parsers (like tabula-py or pdfplumber) are used.
    # We will build a text parser parsing line patterns containing Rule ID indicators
    lines = full_text.split("\n")
    headers = [
        "mapping_rule_id", "source_system", "source_dataset", "source_field",
        "source_data_type", "target_standard", "target_domain", "target_field",
        "target_data_type", "controlled_terminology", "transformation_logic",
        "business_rules", "sql_snippet", "comments"
    ]
    
    for line in lines:
        if line.startswith("STTM_"):
            # Simple splitter logic based on comma, semicolon, or tabular spaces
            parts = [p.strip() for p in line.split(",") if p.strip()]
            if len(parts) >= 5:
                row_dict = {h: "N/A" for h in headers}
                for i, part in enumerate(parts):
                    if i < len(headers):
                        row_dict[headers[i]] = part
                records.append(row_dict)
                
    return records

def _sync_records_to_datastores(records: List[Dict[str, Any]], job_id: int, db: Session):
    for r in records:
        # Standardize keys to map SQLAlchemy model fields
        mapping_id = r.get("mapping_rule_id", r.get("rule_id", ""))
        if not mapping_id or mapping_id == "N/A":
            # Skip rows missing IDs or generate generic one
            continue
            
        # 1. Save relational DB entry (SQLAlchemy)
        rule_db = db.query(MappingRule).filter(MappingRule.mapping_rule_id == mapping_id).first()
        if not rule_db:
            rule_db = MappingRule(mapping_rule_id=mapping_id)
            db.add(rule_db)
            
        rule_db.source_system = r.get("source_system", "N/A")
        rule_db.source_dataset = r.get("source_dataset", "N/A")
        rule_db.source_field = r.get("source_field", "N/A")
        rule_db.source_data_type = r.get("source_data_type", "N/A")
        rule_db.target_standard = r.get("target_standard", "N/A")
        rule_db.target_domain = r.get("target_domain", r.get("domain", "N/A"))
        rule_db.target_field = r.get("target_field", "N/A")
        rule_db.target_data_type = r.get("target_data_type", "N/A")
        rule_db.controlled_terminology = r.get("controlled_terminology", "N/A")
        rule_db.transformation_logic = r.get("transformation_logic", "N/A")
        rule_db.business_rules = r.get("business_rules", "N/A")
        rule_db.sql_snippet = r.get("sql_snippet", "N/A")
        rule_db.comments = r.get("comments", "N/A")
        rule_db.job_id = job_id
        
        # Save change to SQLite/PostgreSQL
        db.commit()

        # 2. Add representation to Vector Database for RAG semantic queries
        combined_text = (
            f"Mapping Rule ID: {mapping_id}\n"
            f"Source Field: {rule_db.source_dataset}.{rule_db.source_field} ({rule_db.source_data_type})\n"
            f"Target Field: {rule_db.target_domain}.{rule_db.target_field} ({rule_db.target_data_type})\n"
            f"Transformation Logic: {rule_db.transformation_logic}\n"
            f"Business Rules: {rule_db.business_rules}\n"
            f"SQL Snippet: {rule_db.sql_snippet}"
        )
        
        metadata = {
            "mapping_rule_id": mapping_id,
            "target_domain": rule_db.target_domain,
            "target_field": rule_db.target_field,
            "source_dataset": rule_db.source_dataset,
            "source_field": rule_db.source_field
        }
        vector_service.upsert_mapping(mapping_id, combined_text, metadata)
        
        # 3. Insert graph relationships into Knowledge Graph (Neo4j)
        graph_service.create_mapping_nodes({
            "mapping_rule_id": mapping_id,
            "source_system": rule_db.source_system,
            "source_dataset": rule_db.source_dataset,
            "source_field": rule_db.source_field,
            "target_standard": rule_db.target_standard,
            "target_domain": rule_db.target_domain,
            "target_field": rule_db.target_field,
            "business_rules": rule_db.business_rules,
            "sql_snippet": rule_db.sql_snippet
        })
        
        # 4. Assert RDF relationships in RDFLib Ontology Framework
        ontology_service.add_mapping_triple(
            mapping_rule_id=mapping_id,
            field_name=rule_db.target_field,
            domain_name=rule_db.target_domain
        )
