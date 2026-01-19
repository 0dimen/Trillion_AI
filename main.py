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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # 1. 어떤 필드가 문제인지 출력
    print(f"❌ 검증 에러 발생: {exc.errors()}")
    # 2. 서버가 실제로 받은 바디 내용 출력
    body = await request.body()
    print(f"📩 실제 받은 데이터: {body.decode()}")
    
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": body.decode()},
    )