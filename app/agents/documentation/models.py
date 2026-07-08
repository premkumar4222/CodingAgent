from pydantic import BaseModel, Field

class DocumentationResponse(BaseModel):
    technical_doc: str = Field(description="Markdown-formatted technical documentation detailing the transformations, business context, and code APIs.")
    data_lineage: str = Field(description="Markdown-formatted section illustrating the data flow, using a Mermaid graph visualization.")
