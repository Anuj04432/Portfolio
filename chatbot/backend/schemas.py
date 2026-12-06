from pydantic import BaseModel, Field, ConfigDict
from typing import Literal ,Optional,List


class ChatMessage(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    role: Literal["user","assistant"]
    content :str =  Field(...,min_length=1,max_length=2000,description="The memory of stored chat message")

class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(...,min_length=1,max_length=1000,description="Question that is asked")
    history : List[ChatMessage] = Field(default_factory=list,max_length=10)

class ChatResponse(BaseModel):
    answer: str
    sources : Optional[List[str]] = None

class HealthResponse(BaseModel):
    status : Literal["ok","error"]
    chunk_loaded : Optional[int] = None

