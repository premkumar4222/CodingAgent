from pydantic import BaseModel, Field
from typing import Optional

class TestingResponse(BaseModel):
    pytest: Optional[str] = Field(default=None, description="Pytest code containing unit tests for the Python transformations.")
    junit: Optional[str] = Field(default=None, description="JUnit code containing unit tests for the Java transformations.")
