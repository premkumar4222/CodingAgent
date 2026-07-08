from pydantic import BaseModel
from typing import List, Dict, Any

class RetrievalResult(BaseModel):
    rule_id: str
    source_field: str
    target_field: str
    transformation_logic: str
    business_rules: str
    sql_snippet: str
    score: float
