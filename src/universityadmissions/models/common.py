"""Shared Pydantic base model configuration."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class UAModel(BaseModel):
    """Base model preserving exact website JSON field names and unknown extra fields."""

    model_config = ConfigDict(
        populate_by_name=True,
        extra="allow",
    )
