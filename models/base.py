# models/responses.py
from typing import TypeVar, Generic, Optional, List, Dict, Any
from pydantic import BaseModel, Field

T = TypeVar('T')


class BaseResponse(BaseModel, Generic[T]):
    statusCode: int = Field(..., description="HTTP 상태 코드")
    message: str = Field(..., description="응답 메시지")
    data: Optional[T] = Field(None, description="응답 데이터")

