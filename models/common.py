# models/common.py
from typing import Optional
from pydantic import BaseModel, Field
from .base import BaseResponse

class ErrorData(BaseModel):
    """에러 상세 정보"""
    error: str = Field(..., description="에러 메시지")
    raw_response: Optional[str] = Field(None, description="원본 응답 (디버깅용)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "error": "JSON 파싱 실패",
                "raw_response": "{invalid json..."
            }
        }


# 타입 별칭
ErrorResponse = BaseResponse[ErrorData]
EmptyResponse = BaseResponse[None]