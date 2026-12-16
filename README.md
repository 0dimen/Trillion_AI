# SO:U+ AI 서버

통신사 상담 내용을 **주제별 질문과 답변으로 구조화**하고, 어려운 용어를 풀이하며, 추가 질문에 답하는 AI 서버입니다.

[서비스 보기](https://trillion-fe.vercel.app) · [프런트엔드](https://github.com/Ureca3rd-FE/Trillion-FE) · [백엔드](https://github.com/Ureca3rd-FE/Trillion-BE)

<img width="800" alt="SO:U+ 서비스 소개" src="https://github.com/user-attachments/assets/683567e3-ceda-43f8-a297-a67a49ad7d48" />

| 항목 | 내용 |
|---|---|
| 기간 | 2026.01 |
| 팀 구성 | 4명 |
| 담당 | AI 서버 개발, 백엔드 Gemini 초기 연동, 용어 풀이 팝업 |
| 기술 | Python, FastAPI, Pydantic, Gemini, Docker |

## 해결하려는 문제

상담이 끝나면 고객은 안내받은 요금제와 절차를 다시 확인하기 어렵습니다. SO:U+는 상담 내용을 요약해 보관하고, 필요할 때 다시 찾아 활용하도록 돕습니다.

## 담당한 작업

- **AI 서버**: 상담 요약, 용어 검색, 추가 질문 API 설계와 구현
- **지식 자료**: 통신 용어, 요금제, 로밍 정보를 수집해 JSON으로 정리
- **백엔드**: Gemini API 초기 연동 ([PR #14](https://github.com/Ureca3rd-FE/Trillion-BE/pull/14))
- **프런트엔드**: 요약문 속 용어를 누르면 뜻을 보여 주는 팝업 ([PR #43](https://github.com/Ureca3rd-FE/Trillion-FE/pull/43))

## 처리 흐름

```mermaid
flowchart LR
    A[상담 내용] --> B[FastAPI]
    K[용어·요금제·로밍 자료] --> C[Gemini 컨텍스트 캐시]
    B --> C
    C --> D[JSON 추출]
    D --> E[Pydantic 구조 검증]
    E --> F[요약 화면]
```

## 주요 설계

### 1. 반복되는 지식 자료를 캐시로 분리

요청마다 같은 지시문과 요금제 자료를 보내지 않도록 Gemini 컨텍스트 캐시에 저장합니다. 캐시 유효 시간은 60분이며, 만료 후 첫 요청에서 다시 생성합니다.

### 2. AI 응답을 화면에서 쓸 수 있는 구조로 변환

AI가 JSON을 코드 블록으로 감싸 반환하는 경우에도 본문을 추출합니다. 이후 Pydantic 모델로 `주제 → 질문 → 답변` 구조를 검증하고, 답변은 본문, 단계, 카드 유형으로 나눕니다. 단계 안내는 형식이 조금 달라도 화면이 쓰는 목록으로 통일합니다.

### 3. 요약문에 용어 풀이를 연결

요약문에서 처음 나오는 용어를 `{{용어::뜻}}` 형식으로 표시하도록 설계했습니다. 화면에서는 용어를 누르면 팝업으로 뜻을 보여 줍니다. 상위 요소의 레이아웃과 애니메이션에 위치가 영향을 받는 문제는 React Portal로 해결했습니다.

## API

| 메서드 | 주소 | 기능 |
|---|---|---|
| POST | `/api/summary` | 상담 내용 요약 |
| POST | `/api/summary/question` | 요약을 바탕으로 추가 질문에 답변 |
| GET | `/api/dictionary/{word}` | 통신 용어 검색 |

## 실행 방법

`.env` 파일에 `GOOGLE_API_KEY`를 설정한 뒤 실행합니다.

```bash
docker build -t sou-ai .
docker run --env-file .env -p 8000:8000 sou-ai
```

API 문서: http://localhost:8000/docs

테스트는 외부 API를 호출하지 않으며, `pip install pytest httpx` 후 `pytest`로 실행합니다.

## 한계와 개선 계획

- 요약 정확도를 측정하는 평가 자료가 없습니다.
- 요금제와 로밍 정보는 수집 시점 기준이며 자동으로 갱신되지 않습니다.
- 본문과 카드 유형은 세부 내용까지 검증하지 않아, 유형별 모델을 추가할 계획입니다.

## 팀

[강현우](https://github.com/hyunw-kang) · [김주희](https://github.com/joooii) · [김채원](https://github.com/0dimen) · [나원빈](https://github.com/tray0244)
