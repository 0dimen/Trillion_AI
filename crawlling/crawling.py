"""
🎯 LGU+ 크롤러 - 스크린샷 + Ollama Vision 버전
"""

import undetected_chromedriver as uc
import json
import time
import base64
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, field
import requests
from bs4 import BeautifulSoup
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


# ============================================
# 데이터 구조 정의
# ============================================

@dataclass
class Benefit:
    icon_type: str
    text: str


@dataclass
class Pricing:
    monthly_price: int
    original_price: int
    discount_amount: int = 0
    currency: str = "원"
    discount_label: str = ""


@dataclass
class Plan:
    plan_id: str
    plan_name: str
    speed: str = ""
    main_description: str = ""
    target_users: str = ""
    badges: List[str] = field(default_factory=list)
    benefits: List[Benefit] = field(default_factory=list)
    pricing: Optional[Pricing] = None
    cta_buttons: Dict[str, str] = field(default_factory=dict)
    detailed_info: Dict = field(default_factory=dict)


@dataclass
class Category:
    category_id: str
    category_name: str
    category_url: str = ""
    plans: List[Plan] = field(default_factory=list)


@dataclass
class Website:
    website_name: str = "LGU+"
    crawled_at: str = ""
    categories: List[Category] = field(default_factory=list)
    total_plans: int = 0


# ============================================
# Cloudflare 우회 크롤러
# ============================================

class CloudflareCrawler:
    """Cloudflare를 우회하는 크롤러"""
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver = None
        self.website = Website(crawled_at=datetime.now().isoformat())
    
    def init_browser(self):
        """undetected-chromedriver로 브라우저 초기화"""
        print("\n🌐 Cloudflare 우회 브라우저 시작 중...")
        try:
            self.driver = uc.Chrome(headless=self.headless)
            print("✓ 브라우저 준비 완료 (Cloudflare 우회 활성화)")
            return True
        except Exception as e:
            print(f"❌ 브라우저 시작 오류: {e}")
            return False
    
    def close_browser(self):
        """브라우저 종료"""
        try:
            if self.driver:
                self.driver.quit()
            print("✓ 브라우저 종료")
        except:
            pass
    
    def navigate_to_page(self, url: str, wait_time: int = 5) -> bool:
        """페이지 방문"""
        print(f"🔗 페이지 방문: {url}")
        try:
            self.driver.get(url)
            time.sleep(wait_time)
            print(f"✓ 페이지 로드 완료")
            return True
        except Exception as e:
            print(f"⚠️ 페이지 로드 오류: {e}")
            return False
    
    def get_page_content(self) -> str:
        """현재 페이지의 HTML 가져오기"""
        try:
            return self.driver.page_source
        except Exception as e:
            print(f"⚠️ 페이지 내용 가져오기 오류: {e}")
            return ""
    
    def get_screenshot(self) -> bytes:
        """페이지 스크린샷"""
        try:
            screenshot = self.driver.get_screenshot_as_png()
            print(f"✓ 스크린샷 완료 ({len(screenshot)} bytes)")
            return screenshot
        except Exception as e:
            print(f"⚠️ 스크린샷 오류: {e}")
            return b""


# ============================================
# Ollama Vision 분석
# ============================================

class OllamaVisionAnalyzer:
    """Ollama 비전 모델을 사용한 스크린샷 분석"""
    
    def __init__(self, model: str = "llava", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.endpoint = f"{base_url}/api/generate"
    
    def is_available(self) -> bool:
        """Ollama 서버 확인"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=2)
            if response.status_code == 200:
                # llava 모델이 있는지 확인
                models = response.json().get('models', [])
                model_names = [m.get('name', '') for m in models]
                has_vision_model = any('llava' in name.lower() for name in model_names)
                
                if not has_vision_model:
                    print(f"⚠️ 비전 모델이 없습니다. 'ollama pull llava' 실행 필요")
                    return False
                
                return True
        except:
            return False
    
    def analyze_screenshot(self, image_bytes: bytes, category: str) -> Optional[List[Plan]]:
        """스크린샷 분석해서 요금제 추출"""
        print(f"🤖 Ollama Vision으로 이미지 분석: {category}")
        print(f"   이미지 크기: {len(image_bytes) / 1024:.1f} KB")
        
        # 이미지를 base64로 인코딩
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        prompt = """이 이미지는 LGU+ 인터넷 요금제 페이지입니다. 

화면에 보이는 모든 요금제 정보를 찾아서 JSON 배열로만 응답하세요.

각 요금제에서 찾아야 할 정보:
- plan_name: 요금제 이름 (예: "인터넷 1000Mbps")
- speed: 인터넷 속도 (예: "1000Mbps", "500Mbps")
- monthly_price: 월 요금을 숫자로 (예: 38000)
- original_price: 원래 가격을 숫자로 (할인 전 가격, 없으면 monthly_price와 동일)
- main_description: 주요 설명이나 특징
- target_users: 대상 고객 (예: "1인 가구", "가족", "게이머")

JSON 형식 (다른 설명 없이 JSON만):
[
  {
    "plan_name": "요금제 이름",
    "speed": "1000Mbps",
    "monthly_price": 38000,
    "original_price": 45000,
    "main_description": "주요 설명",
    "target_users": "대상"
  }
]"""
        
        try:
            print(f"📤 비전 모델 분석 요청 중... (최대 90초 대기)")
            
            response = requests.post(
                self.endpoint,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": [image_base64],
                    "stream": False,
                    "format": "json",
                    "options": {
                        "temperature": 0.1,
                        "num_predict": 1000
                    }
                },
                timeout=90  # 이미지 분석은 시간이 더 걸림
            )
            
            print(f"📥 응답 상태: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                response_text = result.get("response", "").strip()
                
                print(f"📝 응답 길이: {len(response_text)} 문자")
                print(f"📝 응답 미리보기:\n{response_text[:400]}")
                
                if not response_text:
                    print("⚠️ 응답이 비어있습니다")
                    return None
                
                try:
                    # JSON 파싱 시도
                    plans_data = json.loads(response_text)
                    
                    # 리스트가 아니면 JSON 부분 찾기
                    if not isinstance(plans_data, list):
                        json_start = response_text.find('[')
                        json_end = response_text.rfind(']') + 1
                        if json_start != -1 and json_end > json_start:
                            json_str = response_text[json_start:json_end]
                            plans_data = json.loads(json_str)
                    
                    if not isinstance(plans_data, list):
                        print("⚠️ JSON 응답이 배열 형식이 아닙니다")
                        return None
                    
                    print(f"✓ JSON 파싱 성공: {len(plans_data)}개 항목")
                    
                    plans = []
                    for idx, data in enumerate(plans_data):
                        try:
                            plan = Plan(
                                plan_id=f"{category}_{idx}",
                                plan_name=str(data.get("plan_name", "")).strip(),
                                speed=str(data.get("speed", "")).strip(),
                                main_description=str(data.get("main_description", "")).strip(),
                                target_users=str(data.get("target_users", "")).strip(),
                                pricing=Pricing(
                                    monthly_price=int(data.get("monthly_price", 0)),
                                    original_price=int(data.get("original_price", 0))
                                ) if data.get("monthly_price") else None
                            )
                            
                            # 최소한의 데이터가 있는 경우만 추가
                            if plan.plan_name and plan.pricing:
                                plans.append(plan)
                                print(f"  ✓ {plan.plan_name} - {plan.pricing.monthly_price}원")
                        except Exception as e:
                            print(f"  ⚠️ 항목 {idx} 파싱 오류: {e}")
                            continue
                    
                    print(f"✓ 총 {len(plans)}개 요금제 추출 완료")
                    return plans if plans else None
                    
                except json.JSONDecodeError as e:
                    print(f"⚠️ JSON 파싱 오류: {e}")
                    print(f"⚠️ 원본 응답:\n{response_text[:500]}")
                    return None
            else:
                print(f"⚠️ Ollama 오류: {response.status_code}")
                print(f"⚠️ 응답 내용: {response.text[:500]}")
                return None
        
        except requests.exceptions.Timeout:
            print(f"⚠️ Ollama 타임아웃 (90초 초과)")
            print(f"   모델이 로딩 중이거나 이미지가 너무 복잡할 수 있습니다")
            return None
        except Exception as e:
            print(f"⚠️ 이미지 분석 오류: {e}")
            import traceback
            traceback.print_exc()
            return None


# ============================================
# BeautifulSoup 분석 (Fallback)
# ============================================

class BeautifulSoupAnalyzer:
    """BeautifulSoup을 사용한 HTML 파싱"""
    
    @staticmethod
    def extract_plans_from_html(html: str, category: str) -> List[Plan]:
        """HTML에서 요금제 추출"""
        print(f"📄 BeautifulSoup으로 파싱: {category}")
        
        soup = BeautifulSoup(html, 'html.parser')
        plans = []
        
        plan_cards = soup.find_all(
            ['div', 'section', 'article'],
            class_=lambda x: x and any(
                keyword in x.lower() 
                for keyword in ['plan', 'product', 'price', 'card', 'package', 'item']
            )
        )
        
        print(f"   발견된 카드: {len(plan_cards)}개")
        
        for idx, card in enumerate(plan_cards[:15]):  # 최대 15개
            try:
                text = card.get_text()
                plan_name = ""
                price = 0
                speed = ""
                
                import re
                # 가격 찾기
                price_matches = re.findall(r'(\d{1,3}(?:,\d{3})*)\s*원', text)
                if price_matches:
                    price = int(price_matches[0].replace(',', ''))
                
                # 속도 찾기
                speed_match = re.search(r'(\d+)\s*(Mbps|Gbps|메가|기가)', text, re.IGNORECASE)
                if speed_match:
                    speed = f"{speed_match.group(1)}{speed_match.group(2)}"
                
                # 제목 찾기
                title_elem = card.find(['h1', 'h2', 'h3', 'h4', 'h5', 'strong', 'b'])
                if title_elem:
                    plan_name = title_elem.get_text().strip()
                
                if not plan_name:
                    # 첫 줄을 제목으로
                    lines = [line.strip() for line in text.split('\n') if line.strip()]
                    if lines:
                        plan_name = lines[0][:50]  # 최대 50자
                
                if plan_name and (price > 0 or speed):
                    plan = Plan(
                        plan_id=f"{category}_{idx}",
                        plan_name=plan_name,
                        speed=speed,
                        pricing=Pricing(
                            monthly_price=price,
                            original_price=price
                        ) if price > 0 else None
                    )
                    plans.append(plan)
                    print(f"  ✓ {plan_name} - {price}원 - {speed}")
            
            except Exception as e:
                continue
        
        if plans:
            print(f"✓ {len(plans)}개 요금제 추출")
        else:
            print("⚠️ 추출된 요금제 없음")
        
        return plans


# ============================================
# 메인 크롤러 클래스
# ============================================

class LGUPlusCrawler:
    """LGU+ 크롤러 (스크린샷 + Vision 모델)"""
    
    def __init__(self, use_vision: bool = True, show_browser: bool = False):
        self.crawler = CloudflareCrawler(headless=not show_browser)
        self.use_vision = use_vision
        self.vision_analyzer = OllamaVisionAnalyzer(model="llava") if use_vision else None
        self.website = Website(crawled_at=datetime.now().isoformat())
    
    def crawl(self, category_urls: Dict[str, str]) -> Optional[Dict]:
        """크롤링"""
        print("\n" + "=" * 60)
        print("🚀 LGU+ 크롤링 시작 (스크린샷 + Vision)")
        print("=" * 60)
        
        try:
            if not self.crawler.init_browser():
                return None
            
            vision_available = False
            if self.use_vision and self.vision_analyzer:
                vision_available = self.vision_analyzer.is_available()
                if vision_available:
                    print("✓ Ollama Vision 서버 감지됨 (llava)")
                else:
                    print("⚠️ Ollama Vision 없음 (BeautifulSoup 사용)")
            
            for category_name, url in category_urls.items():
                print(f"\n📌 {category_name}")
                print("=" * 60)
                
                if not self.crawler.navigate_to_page(url, wait_time=7):
                    continue
                
                plans = []
                
                # Vision 모델로 스크린샷 분석 시도
                if vision_available:
                    print("📸 스크린샷 촬영 중...")
                    screenshot_bytes = self.crawler.get_screenshot()
                    
                    if screenshot_bytes:
                        plans = self.vision_analyzer.analyze_screenshot(
                            screenshot_bytes,
                            category_name
                        )
                
                # Fallback: BeautifulSoup
                if not plans:
                    print("\n🔄 BeautifulSoup으로 재시도...")
                    html_content = self.crawler.get_page_content()
                    
                    if html_content:
                        plans = BeautifulSoupAnalyzer.extract_plans_from_html(
                            html_content,
                            category_name
                        )
                
                if plans:
                    category = Category(
                        category_id=category_name.lower(),
                        category_name=category_name,
                        category_url=url,
                        plans=plans
                    )
                    self.website.categories.append(category)
                    print(f"\n✅ {category_name} 완료: {len(plans)}개 요금제")
                else:
                    print(f"\n⚠️ {category_name}: 추출된 요금제 없음")
            
            if not self.website.categories:
                print("\n❌ 크롤링된 데이터가 없습니다")
                return None
            
            return self._create_json_output()
        
        finally:
            self.crawler.close_browser()
    
    def _create_json_output(self) -> Dict:
        """JSON 출력 생성"""
        total_plans = sum(len(cat.plans) for cat in self.website.categories)
        prices = [
            p.pricing.monthly_price
            for cat in self.website.categories
            for p in cat.plans
            if p.pricing
        ]
        
        return {
            "metadata": {
                "website": "LGU+",
                "crawled_at": self.website.crawled_at,
                "crawl_method": "Undetected Chrome + Ollama Vision (llava)",
                "total_categories": len(self.website.categories),
                "total_plans": total_plans
            },
            "summary": {
                "description": "LGU+ 요금제 데이터",
                "price_range": {
                    "min": min(prices) if prices else 0,
                    "max": max(prices) if prices else 0,
                    "currency": "원"
                },
                "categories": [cat.category_name for cat in self.website.categories]
            },
            "categories": [
                {
                    "category_id": cat.category_id,
                    "category_name": cat.category_name,
                    "category_url": cat.category_url,
                    "plans": [
                        {
                            "plan_id": p.plan_id,
                            "plan_name": p.plan_name,
                            "speed": p.speed,
                            "main_description": p.main_description,
                            "target_users": p.target_users,
                            "pricing": {
                                "monthly_price": p.pricing.monthly_price,
                                "original_price": p.pricing.original_price,
                                "currency": p.pricing.currency
                            } if p.pricing else None
                        }
                        for p in cat.plans
                    ]
                }
                for cat in self.website.categories
            ]
        }
    
    def save_json(self, data: Dict, filename: str = "lgu_crawl_data.json"):
        """JSON 파일 저장"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"\n💾 파일 저장: {filename}")
            file_size = len(json.dumps(data, ensure_ascii=False)) / 1024
            print(f"   파일 크기: {file_size:.1f} KB")
            return True
        except Exception as e:
            print(f"❌ 파일 저장 오류: {e}")
            return False


# ============================================
# 실행
# ============================================

if __name__ == "__main__":
    print("\n💡 사용 안내:")
    print("   1. Ollama 서버 실행: ollama serve")
    print("   2. llava 모델 설치: ollama pull llava")
    print("   3. 이 스크립트 실행")
    print()
    
    crawler = LGUPlusCrawler(use_vision=True, show_browser=False)
    
    category_urls = {
        "인터넷": "https://www.lguplus.com/internet-iptv/soho/internet-plan",
    }
    
    result = crawler.crawl(category_urls)
    
    if result:
        print("\n" + "=" * 60)
        print("✅ 크롤링 성공!")
        print("=" * 60)
        print(f"   카테고리: {len(result['categories'])}개")
        print(f"   요금제: {result['metadata']['total_plans']}개")
        
        crawler.save_json(result)
        
        print("\n📋 결과 미리보기:")
        for cat in result['categories']:
            print(f"\n[{cat['category_name']}]")
            for plan in cat['plans'][:3]:  # 처음 3개만
                price_info = f"{plan['pricing']['monthly_price']:,}원" if plan['pricing'] else "가격 정보 없음"
                print(f"  - {plan['plan_name']} ({plan['speed']}) - {price_info}")
    else:
        print("\n❌ 크롤링 실패")