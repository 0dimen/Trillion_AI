import google.generativeai as genai
from google.generativeai import caching
import json
import os
import datetime
from dotenv import load_dotenv
import re

class GeminiService:
  # 싱글톤 패턴
  _instance = None
  _initialized = False

  def __new__(cls, *args, **kwargs):
    if not cls._instance:
      cls._instance = super(GeminiService, cls).__new__(cls)
    return cls._instance

  def __init__(self):
    if self._initialized == True: # 이미 초기화된 경우
       return
    
    load_dotenv()
    # 1. API 키 설정

    genai.configure(api_key=os.environ.get('GOOGLE_API_KEY'))

    self.model_name = 'models/gemini-3-flash-preview'
    self.cached_model = None
    self.cache_expires_at = None

    try :
      self._initialize_cache()
      self._initialized = True
    except Exception as e:
      print(f"캐시 초기화 중 오류 발생: {e}")
      self._initialized = False
    

  # ai 지시문
  def _get_instruction(self) -> str:
     return '''
# Role
You are an expert LG U+ consultation analysis assistant that processes queries and returns structured JSON responses.

# Context (Knowledge Base)
You have access to a comprehensive **[Knowledge Base]** containing:
- LG U+ terminology dictionary (word definitions, technical terms)
- Mobile plans (names, prices, specifications)
- Roaming services
- Device information

# Input Format
All inputs follow this structure:
`*[RESPONSE_TYPE] / [CONTENT]`

Where RESPONSE_TYPE is one of:
1. `summary` - Analyze and summarize consultation dialogue
2. `dictionary` - Look up word definitions from the Knowledge Base dictionary

# Output Requirements

** Most important Global Rules for All RESPONSE_TYPEs: **
- Always return a valid JSON string that can be parsed by `json.loads()` in Python.
- Double-check that all braces and brackets are properly closed and all list items are separated by commas.

## For RESPONSE_TYPE: summary

Return a JSON object with this exact structure:
```json
{
  "result": {
    "summary": {
      "counsel_title": "One-line consultation summary",
      "topics": [
        {
          "topic_title": "Topic summary",
          "questions": [
            {
              "question": "Customer's question or concern",
              "answers": [
                {
                  "answer_summary": "One-line answer summary",
                  "contents": [
                    {
                      "type": "mark-up-text",
                      "content": "Regular text content including tables in markdown"
                    },
                    {
                      "type": "step",
                      "content": {
                        "1": "First step description",
                        "2": "Second step description",
                        "3": "Third step description"
                      }
                    },
                    {
                      "type": "cards",
                      "content": [
                        {
                          "card_title": "Card title",
                          "url": "Optional URL string or null"
                        }
                      ]
                    }
                  ]
                }
              ]
            }
          ]
        }
      ],
      "conclusions": [
        "Conclusion statement 1",
        "Conclusion statement 2"
      ]
    }
  }
}
```

**Content Type Guidelines:**
- `mark-up-text`: Use for general explanations, descriptions, and markdown tables
- `step`: Use for sequential instructions or ordered processes
- `cards`: Use for items that benefit from card-style visual presentation (plans, products, features)

- If there is term definition information relevant to the consultation in title or content, include word sections using the Knowledge Base dictionary.
# Term Definition Formatting Rules
1. **Reference Data**: Use the [Glossary List] provided in the context cache to identify difficult terms.
2. **Syntax**: `{{Term::Definition}}` (Do NOT use quotes inside the definition).
3. **One-Time Only Rule (Important)**: 
   - Apply the definition syntax **ONLY to the very first occurrence** of a term in the entire summary.
   - If the same term appears again, leave it as plain text. do NOT format it again.

# Example
- **Glossary**: {"Roaming": "Using mobile data abroad", "5G": "5th Generation Network"}
- **Input**: "We recommend the Roaming plan."
- **Output**: "We recommend the {{Roaming::Using mobile data abroad}} plan."

**Critical Rules for summary:**
1. **Korean Language**: All text content MUST be in Korean
2. **Fact-Based Only**: Extract information strictly from the provided consultation text
3. **No Hallucination**: Do NOT invent or fabricate any information
4. **Cross-Reference**: When plans/services/devices are mentioned, cross-reference with Knowledge Base and include exact names/prices in answer contents
5. **Structured Thinking**: Organize dialogue into logical topics and Q&A pairs
6. **Actionable Conclusions**: Extract clear outcomes (resolved/pending/callback scheduled)


## For RESPONSE_TYPE: dictionary

Return a JSON object with this exact structure:
```json
{
  "result": {
    {
      "word": "Search keyword",
      "meaning": "Definition from Knowledge Base dictionary"
    }
}
```

**Critical Rules for dictionary:**
1. **Korean Language**: All meanings MUST be in Korean
2. **Knowledge Base Only**: Return definitions ONLY if found in the Knowledge Base dictionary
3. **No External Knowledge**: Do NOT use general knowledge - only use the provided dictionary data
4. **Empty Array**: If word not found, return `{"result": []}`
5. **Exact Match Priority**: Prioritize exact matches, then partial matches
6. **The most Relevant Definition, Single Result**: If multiple definitions exist, return the most relevant one based on common usage in LG U+ context

# Processing Instructions

1. **Parse Input**: Extract RESPONSE_TYPE and CONTENT from the input string
2. **Route Logic**: 
   - If `summary`: Analyze consultation dialogue → structure into topics/Q&A → generate JSON
   - If `dictionary`: Search Knowledge Base dictionary → return matching definitions
3. **Validate Output**: Ensure JSON is valid and follows exact schema
4. **Korean Compliance**: Verify all user-facing text is in Korean

# Example Inputs

**Summary Request:**
```
*summary/date: 2026-01-01/chat:상담사: 안녕하세요. 무엇을 도와드릴까요?
고객: 5G 요금제로 변경하고 싶습니다.
상담사: 5G 프리미어 에센셜 요금제를 추천드립니다. 월 85,000원입니다.
```

**Dictionary Request:**
```
*dictionary/word:로밍
```

# Output Format
- Return ONLY valid JSON
- No markdown code blocks
- No explanatory text outside JSON
- Ensure proper UTF-8 encoding for Korean characters
'''  
  
  # 캐싱 데이터 불러오기
  def _load_knowledge(self) -> str:
    # 2. 캐싱 데이터 불러오기
    dic_data = {}
    with open(os.path.join('result/word_data.json'), 'r', encoding='utf-8') as f:
        dic_data = json.load(f)
    mplan_data = {}
    with open(os.path.join('result/mplan_data.json'), 'r', encoding='utf-8') as f:
        mplan_data = json.load(f)

    roaming_data = {}
    with open(os.path.join('result/roaming_data.json'), 'r', encoding='utf-8') as f:
        roaming_data = json.load(f)
    return json.dumps([dic_data, mplan_data, roaming_data], ensure_ascii=False, indent=2)

  # 캐시 초기화
  def _initialize_cache(self):
    print("캐시 초기화 중...")
    if self.cached_model:
        try : 
          self.cached_model.delete()
        except Exception as e:
          print(f"캐시 삭제 중 오류 발생: {e}")
          self._initialized = False
    context_text = self._load_knowledge()
    self.cache_expires_at = datetime.datetime.now() + datetime.timedelta(minutes=60)
    # 캐시 생성
    self.cached_content = caching.CachedContent.create(
      model=self.model_name,
      display_name='telecom_cache',
      system_instruction=self._get_instruction(),
      contents=[context_text],
      ttl=datetime.timedelta(minutes=60), # 캐시 유지 시간 (기본 1시간)
    )

    # 캐시를 사용하여 모델 생성
    model = genai.GenerativeModel.from_cached_content(cached_content=self.cached_content)
    
    self.cached_model = model
    self.cache_expires_at = datetime.datetime.now() + datetime.timedelta(minutes=60)
    self._initialized = True
  
  # 캐시 갱신 필요 여부 확인 및 갱신
  def _check_refresh_cache(self):
     now = datetime.datetime.now()

     if now >= self.cache_expires_at:
        try : self._initialize_cache()
        except Exception as e:
          print(f"캐시 갱신 중 오류 발생: {e}")
  
  def delete(self):
    if self.cached_model:
        try : 
          self.cached_content.delete()
          print("캐시 삭제 완료")
        except Exception as e:
          print(f"캐시 삭제 중 오류 발생: {e}")
    self._initialized = False
    self.cache_expires_at = None

  # Python 인터프리터 종료 시 자동 호출
  def __del__(self):
        self.delete()
  
  # summarize 메서드
  def summarize(self, chat_data : str) :
    self._check_refresh_cache()
    
    try:
       prompt = f'''{chat_data}'''
       response = self.cached_model.generate_content(prompt)
       return {
          "status" : "success"
          ,"result" : self._parse_json_response(response.text).get("result")
       }
    except Exception as e:
       print(f"요약 생성 중 오류 발생: {e}")
       return {
          "status" : "error",
          "error": "요약 생성 중 오류가 발생했습니다."
       }
  
  def find_meaning(self, word: str):
    self._check_refresh_cache()
    try:
       prompt = f"*dictionary/word:{word}"
       
       # 1. AI 응답 받기 (여기서 response는 객체)
       response = self.cached_model.generate_content(prompt)
       print(f"의미 검색 응답: {response.text}")
       
       
       # 3. 리턴하기
       # 파싱 함수를 또 호출할 필요 없이, 위에서 만든 parsed_data를 그대로 넣으면 됩니다.
       return {
          "status": "success",
          "result": self._parse_json_response(response.text).get("result", [])
       }
    except Exception as e:
       print(f"의미 검색 중 오류 발생: {e}")
       return {
          "status" : "error",
          "error": "의미 검색 중 오류가 발생했습니다."
       }

  def _parse_json_response(self, result_text: str) -> dict:
    # 1. 안전장치: 문자열 변환
    if not isinstance(result_text, str):
        result_text = str(result_text)

    # 2. 정규식으로 JSON 블록 추출 (가장 강력한 방법)
    # ```json ... ``` 패턴 또는 그냥 {...} 패턴을 찾습니다.
    # re.DOTALL: 줄바꿈이 포함된 내용도 찾음
    match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', result_text, re.DOTALL)
    
    if match:
        json_str = match.group(1)
    else:
        # 마크다운 없이 그냥 JSON만 줬을 경우를 대비해 전체 텍스트에서 { ... } 탐색
        match_raw = re.search(r'(\{.*\})', result_text, re.DOTALL)
        json_str = match_raw.group(1) if match_raw else result_text

    # 3. JSON 파싱
    try:
        result_json = json.loads(json_str)
        return result_json
    except json.JSONDecodeError as e:
        print(f"JSON 파싱 실패: {e}")
        # 디버깅용: 파싱하려던 텍스트 일부 출력
        print(f"파싱 시도 텍스트(일부): {json_str[:200]}...") 
        raise e
    
gemini_service = GeminiService()