from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, validator


class OrderStatus(str, Enum):
    pending = "pending"
    processing = "processing"
    completed = "completed"
    cancelled = "cancelled"


class OrderBase(BaseModel):
    patient_first_name: str = Field(..., min_length=1, max_length=100)
    patient_last_name: str = Field(..., min_length=1, max_length=100)
    patient_dob: str = Field(..., description="Date of birth in ISO format YYYY-MM-DD")
    description: Optional[str] = Field(None, max_length=1000)
    status: OrderStatus = OrderStatus.pending

    @validator("patient_dob")
    def validate_iso_date(cls, value: str) -> str:
        try:
            datetime.strptime(value, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError("patient_dob must be YYYY-MM-DD") from exc
        return value


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    description: Optional[str] = Field(None, max_length=1000)
    status: Optional[OrderStatus] = None


class OrderOut(OrderBase):
    id: str
    created_at: datetime
    updated_at: datetime
