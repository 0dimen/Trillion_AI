
from datetime import datetime
from fastapi import APIRouter
from pydantic import BaseModel, Field
from models import SummaryResponse,CounselData, ErrorData
from models.base import BaseResponse

from services.gemini_service import gemini_service

router = APIRouter()

class ChatData(BaseModel):
  chat: str = Field(..., description="상담 내용")
  date: datetime = Field(..., description="상담 날짜")

@router.post("/summary")
def summarize_chat(chat_data: ChatData):
  try:
    prompt = f'''*summary/date:{chat_data.date.strftime("%Y-%m-%d")}/chat:{chat_data.chat}'''
    response = gemini_service.summarize(prompt).get("result")

    if response["status"] == "success":
      result = response.get("result")
      
      if result:
        return BaseResponse[SummaryResponse](
          statusCode=200,
          message="요약 생성 완료",
          data=CounselData(**result)
        )
      else:
        return BaseResponse[None](
            statusCode=404,
            message="요약 결과가 없습니다.",
            data=None
          )

    else:
        print(f"Gemini 에러: {response.get('error')}")
        return BaseResponse[ErrorData](
            statusCode=500,
            message="요약 실패",
            data=ErrorData(
                error=response.get("error", "알 수 없는 오류"),
                raw_response=response.get("raw_response")
            )
        )
  except Exception as e:
    print(f"서버 에러: {type(e).__name__}: {e}")
    return BaseResponse[ErrorData](
        statusCode=500,
        message="서버 오류",
        data=ErrorData(
            error=f"{type(e).__name__}: {str(e)}",
            raw_response=None
        )
    )
