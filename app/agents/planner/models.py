from pydantic import BaseModel, Field
from typing import List

class PlanResponse(BaseModel):
    steps: List[str] = Field(description="The list of plan steps ordered logically to build the requested data transformations.")
