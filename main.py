# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.summary import router as summary_router
from api.dictionary import router as dict_router
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi import Request


app = FastAPI(
    title="Trillion AI Service",
    version="1.0.0",
    description="LG U+ 상담 분석 및 용어 검색 API"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(summary_router, prefix="/api/summary", tags=["Summary"])
app.include_router(dict_router, prefix="/api/dictionary", tags=["Dictionary"])

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # 상담 원문이 기록이나 응답에 남지 않도록 입력값은 제외한다.
    errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    print(f"요청 검증 실패: {request.url.path} {[(e['loc'], e['type']) for e in errors]}")
    return JSONResponse(status_code=422, content={"detail": errors})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
