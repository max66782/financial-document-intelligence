
from typing import Literal

from pydantic import BaseModel, Field


class ReviewResolutionRequest(BaseModel):
    decision: Literal["approved", "rejected"]

    reviewer_notes: str | None = Field(
        default=None,
        max_length=2000,
    )
