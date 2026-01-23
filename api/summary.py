import json
from fastapi import APIRouter
from models.summary import AdditionalAnswerData
from pydantic import BaseModel, Field, field_validator
from models import CounselData, ErrorData
from models.base import BaseResponse


from services.gemini_service import gemini_service

router = APIRouter()

class ChatData(BaseModel):
  date: str = Field(..., description="상담 날짜")
  chat: str = Field(..., description="상담 내용")

@router.post("")
def summarize_chat(chat_data: ChatData):
  
  print(f"요청 받은 상담 데이터: {chat_data}")
  try:
    prompt = f'''*summary/date:{chat_data.date}/chat:{chat_data.chat}'''
    response = gemini_service.summarize(prompt)
    print(response)
    print("요청 받은 데이터")

    if response.get("status") == "success":
      result = response.get("result")
      
      if result:
        return BaseResponse[CounselData](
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

class AdditionalQuestionData(BaseModel):
  question : str = Field(..., description="추가 질문 내용")
  summary: str = Field(..., description="상담 요약 내용")

  @field_validator('summary', mode='before')
  @classmethod
  def handle_json_input(cls, v):
      if isinstance(v, dict):  # 객체로 들어오면
          return json.dumps(v, ensure_ascii=False)  # 문자열로 변환
      return v

@router.post("/question")
def question(question_data: AdditionalQuestionData):
  try:
    response = gemini_service.question(question_data.summary, question_data.question)
    print(response)
    print("요청 받은 추가 질문 데이터")

    if response.get("status") == "success":
      result = response.get("result")
      
      if result:
        return BaseResponse[AdditionalAnswerData](
          statusCode=200,
          message="추가 질문 답변 생성 완료",
          data=AdditionalAnswerData(**result)
        )
      else:
        return BaseResponse[None](
            statusCode=404,
            message="추가 질문 답변 결과 없음",
            data=None
          )

    else:
        print(f"Gemini 에러: {response.get('error')}")
        return BaseResponse[ErrorData](
            statusCode=500,
            message="추가 질문 답변 생성 실패",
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