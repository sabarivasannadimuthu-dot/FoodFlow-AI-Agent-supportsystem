"""Pydantic models used for validation."""
from typing import Literal
from pydantic import BaseModel, Field

Role = Literal["customer", "delivery_partner", "restaurant", "supervisor"]


class Session(BaseModel):
    """Who is asking. Created by the application, NEVER by the LLM or the chat text."""
    role: Role = "customer"
    user_id: str = Field(pattern=r"^(CUS\d{4}|DP\d{3}|RST\d{3}|SUP\d{3})$")


class UserMessage(BaseModel):
    text: str = Field(min_length=2, max_length=1000)
