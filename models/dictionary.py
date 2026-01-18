# models/dictionary.py
from typing import List
from pydantic import BaseModel, Field
from .base import BaseResponse

# Dictionary 응답
class WordResult(BaseModel):
    """단어 검색 결과 아이템"""
    word: str = Field(..., description="단어")
    meaning: str = Field(..., description="의미")

    class Config:
        json_schema_extra = {
            "example": {
                "word": "로밍",
                "meaning": "해외에서 국내 휴대폰을 사용할 수 있는 서비스"
            }
        }

DictionaryResponse = BaseResponse[WordResult]