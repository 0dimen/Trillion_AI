# api/dictionary.py
from fastapi import APIRouter
from services.gemini_service import gemini_service
from models import WordResult, ErrorData, BaseResponse

router = APIRouter()

@router.get("/dictionary/{word}")
def find_word(word: str):
    response = gemini_service.find_meaning(word)
    print(response)
    if response["status"] == "success":
        result = response.get("result")
        if result != []:
            return BaseResponse[WordResult](
                statusCode=200,
                message="검색 성공",
                data=WordResult(
                    word=result["word"],
                    meaning=result["meaning"]
                )
            )
        else:
            # 검색 결과 없음
            return BaseResponse[None](
                statusCode=404,
                message="검색 결과가 없습니다",
                data=None
            )
    else:
        # 에러 응답
        return BaseResponse[ErrorData](
            statusCode=500,
            message="검색 실패",
            data=ErrorData(
                error=response.get("error", "알 수 없는 오류"),
                raw_response=response.get("raw_response")
            )
        )
    