
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict


class ToolRequest(BaseModel):
    """Standard request format for all eight tools."""

    model_config = ConfigDict(extra="forbid")

    caller_id: str = Field(min_length=1)
    role: Literal["teen", "parent", "coach"]
    args: dict = Field(default_factory=dict)
