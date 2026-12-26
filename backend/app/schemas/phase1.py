from typing import Optional

from pydantic import BaseModel, Field


class UploadResponse(BaseModel):
    crop: str
    visible_symptoms: list[str] = Field(default_factory=list)
    possible_diseases: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    image_quality: str
    advisory_summary: str
    disclaimer: str


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1)
    language: str = "en"
    crop: Optional[str] = None
    disease_context: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    language: str
    sources: list[str] = Field(default_factory=list)


class TranscribeResponse(BaseModel):
    transcript: str
    language: str


class ReportRequest(BaseModel):
    crop: str = Field(..., min_length=1)
    growth_stage: Optional[str] = None
    visible_symptoms: list[str] = Field(default_factory=list)
    possible_diseases: list[str] = Field(default_factory=list)
    preventive_advice: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    language: str = "en"
