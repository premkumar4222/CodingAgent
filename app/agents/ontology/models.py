from pydantic import BaseModel
from typing import List, Optional

class ConceptRelationship(BaseModel):
    concept: str
    label: str
    domain: Optional[str] = None
    domain_label: Optional[str] = None
