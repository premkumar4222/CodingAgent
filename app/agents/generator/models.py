from pydantic import BaseModel, Field
from typing import Optional

class CodeResponse(BaseModel):
    python: Optional[str] = Field(default=None, description="Production-ready Python code implementing the transformations.")
    java: Optional[str] = Field(default=None, description="Production-ready Java code implementing the transformations.")
    pyspark: Optional[str] = Field(default=None, description="Production-ready PySpark code implementing the transformations.")
    sql: Optional[str] = Field(default=None, description="Production-ready SQL script implementing the transformations.")
