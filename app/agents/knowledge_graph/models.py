from pydantic import BaseModel
from typing import List, Dict, Any

class LineageRelation(BaseModel):
    from_node: str
    relation_type: str
    to_node: str
