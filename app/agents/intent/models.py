from pydantic import BaseModel, Field
from typing import List, Dict, Any

class IntentResponse(BaseModel):
    intent_type: str = Field(description="The classified intent, e.g., 'code_generation', 'explanation', 'validation', 'documentation', 'test_generation', or 'unknown'")
    target_domains: List[str] = Field(default=[], description="The list of target CDISC domains mentioned, e.g., ['DM', 'AE', 'LB']")
    target_fields: List[str] = Field(default=[], description="The list of target variables or columns, e.g., ['AGE', 'USUBJID', 'AETERM']")
    entities: Dict[str, Any] = Field(default={}, description="Extracted entities such as coding standards, rule IDs (STTM_DM_001), source fields, etc.")
