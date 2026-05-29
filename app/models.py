from pydantic import BaseModel


class ChatRequest(BaseModel):
    message: str
    session_id: str


class ChatResponse(BaseModel):
    response: str
    sources: list[str]
    session_id: str
    provider: str


class HealthResponse(BaseModel):
    status: str
    provider: str
    collection_count: int
