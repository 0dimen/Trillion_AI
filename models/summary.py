# models/summary.py
from enum import Enum
from typing import List, Any
from pydantic import BaseModel, Field, model_validator
from .base import BaseResponse

class StepItem(BaseModel):
    """순서가 있는 안내의 한 단계"""
    step: int = Field(..., description="단계 번호")
    text: str = Field(..., description="단계 설명")


class Content(BaseModel):
    """답변 컨텐츠"""
    type: str = Field(
        ..., 
        description="컨텐츠 타입",
        examples=["mark-up-text", "step", "cards"]
    )
    content: Any = Field(..., description="실제 컨텐츠 (타입에 따라 다름)")

    @model_validator(mode="after")
    def normalize_steps(self):
        """단계 안내를 화면이 사용하는 [{step, text}] 목록으로 맞춘다."""
        if self.type != "step":
            return self

        steps = self.content
        if isinstance(steps, dict):
            if "step" in steps:
                steps = [steps]
            else:  # {"1": "설명", "2": "설명"} 형식
                steps = [{"step": key, "text": text} for key, text in steps.items()]
        if not isinstance(steps, list):
            raise ValueError("단계 안내는 목록이어야 합니다.")

        self.content = [StepItem.model_validate(step).model_dump() for step in steps]
        return self
    
    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "type": "mark-up-text",
                    "content": "5G 프리미어 에센셜 요금제는 월 85,000원이며, 데이터 무제한을 제공합니다."
                },
                {
                    "type": "step",
                    "content": [
                        {"step": 1, "text": "고객센터(114) 연결"},
                        {"step": 2, "text": "본인 인증 진행"},
                        {"step": 3, "text": "요금제 변경 신청"},
                        {"step": 4, "text": "변경 완료 문자 수신"}
                    ]
                },
                {
                    "type": "cards",
                    "content": [
                        {
                            "card_title": "5G 프리미어 에센셜",
                            "url": "https://www.lguplus.com/mobile/plan/mplan/plan-all/LPZ0026374"
                        },
                        {
                            "card_title": "5G 시그니처",
                            "url": "https://www.lguplus.com/mobile/plan/mplan/plan-all/LPZ0026375"
                        }
                    ]
                }
            ]
        }

class Answer(BaseModel):
    """답변"""
    answer_summary: str = Field(..., description="답변 한 줄 요약")
    contents: List[Content] = Field(default_factory=list, description="답변 컨텐츠 리스트")
    
    class Config:
        json_schema_extra = {
            "example": {
                "answer_summary": "5G 프리미어 에센셜 요금제 안내 및 변경 절차 설명",
                "contents": [
                    {
                        "type": "mark-up-text",
                        "content": "5G 프리미어 에센셜 요금제는 월 85,000원이며, 데이터 무제한을 제공합니다. | 요금제 | 월정액 | 데이터 |\n| --- | --- | --- |\n| 5G 프리미어 에센셜 | 85,000원 | 무제한 |"
                    },
                    {
                        "type": "step",
                        "content": [
                            {"step": 1, "text": "고객센터(114) 연결"},
                            {"step": 2, "text": "본인 인증 진행"},
                            {"step": 3, "text": "요금제 변경 신청"}
                        ]
                    },
                    {
                        "type": "cards",
                        "content": [
                            {
                                "card_title": "5G 프리미어 에센셜",
                                "url": "https://www.lguplus.com/mobile/plan/mplan/plan-all/LPZ0026374"
                            }
                        ]
                    }
                ]
            }
        }

class Question(BaseModel):
    """질문"""
    question: str = Field(..., description="고객의 질문 또는 고민사항")
    answers: List[Answer] = Field(default_factory=list, description="답변 리스트")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "5G 요금제로 변경하고 싶은데 어떤 요금제가 좋을까요?",
                "answers": [
                    {
                        "answer_summary": "고객 사용 패턴에 따른 요금제 추천",
                        "contents": [
                            {
                                "type": "mark-up-text",
                                "content": "데이터를 많이 사용하신다면 5G 프리미어 에센셜을 추천드립니다."
                            }
                        ]
                    }
                ]
            }
        }

class CounselCategory(str, Enum):
    """상담 카테고리"""
    PLAN = "요금제"
    ROAMING = "로밍"
    BILLING = "요금 및 납부"
    SERVICE = "서비스"

class Topic(BaseModel):
    """토픽"""
    topic_title: str = Field(..., description="토픽 제목")
    questions: List[Question] = Field(default_factory=list, description="질문 리스트")
    
    class Config:
        json_schema_extra = {
            "example": {
                "topic_title": "5G 요금제 변경",
                "questions": [
                    {
                        "question": "5G 요금제로 변경하고 싶습니다",
                        "answers": [
                            {
                                "answer_summary": "5G 프리미어 에센셜 요금제 안내",
                                "contents": [
                                    {
                                        "type": "mark-up-text",
                                        "content": "5G 프리미어 에센셜은 월 85,000원입니다."
                                    },
                                    {
                                        "type": "cards",
                                        "content": [
                                            {
                                                "card_title": "5G 프리미어 에센셜",
                                                "url": "https://www.lguplus.com/mobile/plan/mplan/plan-all/LPZ0026374"
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "question": "요금제 변경 방법을 알려주세요",
                        "answers": [
                            {
                                "answer_summary": "요금제 변경 절차 안내",
                                "contents": [
                                    {
                                        "type": "step",
                                        "content": [
                                            {"step": 1, "text": "고객센터(114) 연결"},
                                            {"step": 2, "text": "본인 인증 진행"},
                                            {"step": 3, "text": "요금제 변경 신청"},
                                            {"step": 4, "text": "변경 완료 문자 수신"}
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ]
            }
        }

class Summary(BaseModel):
    """요약 정보"""
    counsel_title: str = Field(..., description="상담 한 줄 요약")
    category : str = Field(..., description="상담 카테고리")
    topics: List[Topic] = Field(default_factory=list, description="토픽 리스트")
    conclusions: List[str] = Field(default_factory=list, description="상담 결론들")
    
    class Config:
        json_schema_extra = {
            "example": {
                "counsel_title": "5G 요금제 변경 및 해지 위약금 문의",
                "category":"요금제",
                "topics": [
                    {
                        "topic_title": "5G 요금제 변경",
                        "questions": [
                            {
                                "question": "5G 요금제로 변경하고 싶습니다",
                                "answers": [
                                    {
                                        "answer_summary": "5G 프리미어 에센셜 요금제 안내",
                                        "contents": [
                                            {
                                                "type": "mark-up-text",
                                                "content": "5G 프리미어 에센셜은 월 85,000원이며, 데이터 무제한을 제공합니다."
                                            },
                                            {
                                                "type": "cards",
                                                "content": [
                                                    {
                                                        "card_title": "5G 프리미어 에센셜",
                                                        "url": "https://www.lguplus.com/mobile/plan/mplan/plan-all/LPZ0026374"
                                                    },
                                                    {
                                                        "card_title": "5G 시그니처",
                                                        "url": "https://www.lguplus.com/mobile/plan/mplan/plan-all/LPZ0026375"
                                                    }
                                                ]
                                            }
                                        ]
                                    }
                                ]
                            },
                            {
                                "question": "요금제 변경 절차가 궁금합니다",
                                "answers": [
                                    {
                                        "answer_summary": "온라인 및 고객센터를 통한 변경 방법 안내",
                                        "contents": [
                                            {
                                                "type": "step",
                                                "content": [
                                                    {"step": 1, "text": "LG U+ 홈페이지 또는 앱 접속"},
                                                    {"step": 2, "text": "로그인 후 요금제 변경 메뉴 선택"},
                                                    {"step": 3, "text": "원하는 요금제 선택"},
                                                    {"step": 4, "text": "변경 신청 완료"}
                                                ]
                                            },
                                            {
                                                "type": "mark-up-text",
                                                "content": "또는 고객센터(114)로 전화하셔서 변경 가능합니다."
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    },
                    {
                        "topic_title": "해지 위약금 문의",
                        "questions": [
                            {
                                "question": "지금 해지하면 위약금이 얼마인가요?",
                                "answers": [
                                    {
                                        "answer_summary": "약정 기간 및 위약금 계산 안내",
                                        "contents": [
                                            {
                                                "type": "mark-up-text",
                                                "content": "현재 약정 기간이 6개월 남아있으며, 위약금은 약 12만원입니다. 약정 만료까지 기다리시면 위약금 없이 해지 가능합니다."
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ],
                "conclusions": [
                    "5G 프리미어 에센셜 요금제로 변경 신청 완료",
                    "약정 만료 후 해지 권장으로 안내 완료"
                ]
            }
        }

class CounselData(BaseModel):
    """상담 데이터"""
    summary: Summary = Field(..., description="요약 정보")
    
    class Config:
        json_schema_extra = {
            "example": {
                "summary": {
                    "counsel_title": "5G 요금제 변경 및 해지 위약금 문의",
                    "topics": [
                        {
                            "topic_title": "5G 요금제 변경",
                            "questions": [
                                {
                                    "question": "5G 요금제로 변경하고 싶습니다",
                                    "answers": [
                                        {
                                            "answer_summary": "5G 프리미어 에센셜 요금제 안내",
                                            "contents": [
                                                {
                                                    "type": "mark-up-text",
                                                    "content": "5G 프리미어 에센셜은 월 85,000원입니다."
                                                }
                                            ]
                                        }
                                    ]
                                }
                            ]
                        }
                    ],
                    "conclusions": ["5G 프리미어 에센셜 요금제로 변경 신청 완료"]
                }
            }
        }

SummaryResponse = BaseResponse[CounselData]
