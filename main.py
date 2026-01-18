# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.summary import router as summary_router
from api.dictionary import router as dict_router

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

@app.get("/")
async def root():
    return {"message": "Trillion AI API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)