from pydantic import BaseModel, Field
from datetime import date

class ReportCreate(BaseModel):
    work_date: date
    description: str = Field(min_length=10)

class ReportResponse(BaseModel):
    id: int
    user_id: str
    work_date: date
    description: str

    class Config:
        from_attributes = True