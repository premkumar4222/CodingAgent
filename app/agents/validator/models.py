from pydantic import BaseModel, Field
from typing import List

class ValidationResponse(BaseModel):
    status: bool = Field(description="True if validation passes (no critical errors or missing rules), False otherwise.")
    issues: List[str] = Field(default=[], description="List of identified issues, missing columns, mismatch data types, or logic gaps.")
    recommendations: List[str] = Field(default=[], description="List of direct recommendations for the generation agent to self-correct the code.")
