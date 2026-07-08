from pydantic import BaseModel
from typing import List, Dict, Any

class UnifiedContext(BaseModel):
    mapping_rules: List[Dict[str, Any]]
    ontology_facts: List[Dict[str, Any]]
    lineage_links: List[Dict[str, Any]]
    coding_standards: Dict[str, Any]
    target_languages: List[str]
