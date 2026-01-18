import json
import time
import os
import re
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options

class LGUplusIntegratedScraper:
    def __init__(self, base_url, headless=True):
        self.base_url = base_url
        self.headless = headless
        self.driver = None
        self.final_result = {} # 최종 결과 저장용

    def setup_driver(self):
        options = Options()
        if self.headless: options.add_argument('--headless=new')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        self.driver = webdriver.Chrome(options=options)
        self.driver.implicitly_wait(5)

    def click_until_more_button_disappears(self):
        """'요금제 더보기' 버튼이 안 보일 때까지 클릭"""
        while True:
            try:
                # 버튼 로딩 대기
                more_btns = self.driver.find_elements(By.CSS_SELECTOR, "button.btn-more")
                if not more_btns or not more_btns[0].is_displayed():
                    break
                
                # 버튼 텍스트 확인 (예: 57/57 이면 끝난 것)
                btn_text = more_btns[0].text
                match = re.search(r'\((\d+)/(\d+)\)', btn_text)
                if match:
                    current, total = match.groups()
                    if current == total: break

                self.driver.execute_script("arguments[0].click();", more_btns[0])
                time.sleep(1.5)
            except:
                break

    def scrape(self):
        self.setup_driver()
        try:
            print("🚀 크롤링 시작...")
            self.driver.get(self.base_url)
            
            # 1. 탭 메뉴 수집 (서브 카테고리)
            WebDriverWait(self.driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "c-tab-slidemenu"))
            )
            tab_elements = self.driver.find_elements(By.CSS_SELECTOR, ".c-tab-slidemenu li a")
            
            # 탭 정보를 리스트에 미리 저장 (세션 만료 방지)
            tabs = []
            for tab in tab_elements:
                tabs.append({
                    "name": tab.text.strip(),
                    "url": tab.get_attribute("data-gtm-click-url")
                })

            for tab in tabs:
                cat_name = tab["name"]
                cat_url = tab["url"]
                
                if not cat_url or cat_url == "javascript:void(0)": continue
                
                print(f"\n📂 카테고리 이동: {cat_name}")
                self.driver.get(cat_url)
                time.sleep(3) # 페이지 로딩 대기

                # 2. 모든 요금제 펼치기
                self.click_until_more_button_disappears()

                # 3. 요금제 리스트 수집
                soup = BeautifulSoup(self.driver.page_source, 'html.parser')
                plan_items = soup.select("ul.plan-list > li")
                
                cat_plans = []
                for item in plan_items:
                    try:
                        # 요금제 이름 및 상세 URL 속성 추출
                        plan_btn = item.select_one("button.btn-plan")
                        plan_name = plan_btn.get_text(strip=True) if plan_btn else "N/A"
                        # 상세 페이지 URL (data-gtm-click-url 속성 사용)
                        detail_url = plan_btn.get_attribute("data-gtm-click-url") 

                        # 2. 만약 없다면, 버튼의 부모 요소 중에 <a> 태그가 있는지 확인
                        if not detail_url:
                            try:
                                parent_link = plan_btn.find_element(By.XPATH, "./ancestor::a")
                                detail_url = parent_link.get_attribute("href")
                            except:
                                detail_url = "N/A"

                        print(f"찾은 URL: {detail_url}")
                        # 1. 버튼 자체의 커스텀 속성에서 URL 찾기 (GTM 추적용 URL)
                        # 가격 정보
                        price_val = item.select_one(".plan-price strong")
                        price = price_val.get_text(strip=True) if price_val else "N/A"
                        
                        # 데이터 및 부가 정보
                        infos = item.select(".plan-info em")
                        data_limit = infos[0].get_text(strip=True) if len(infos) > 0 else "N/A"
                        tethering = infos[1].get_text(strip=True) if len(infos) > 1 else "N/A"
                        
                        # 혜택 리스트 (음성, 문자 등)
                        benefits = {}
                        benefit_tags = item.select(".benefit-area div")
                        for b in benefit_tags:
                            dt = b.select_one("dt")
                            dd = b.select_one("dd")
                            if dt and dd:
                                benefits[dt.get_text(strip=True)] = dd.get_text(strip=True)

                        cat_plans.append({
                            "plan_name": plan_name,
                            "detail_url": detail_url,
                            "price": f"월 {price}원",
                            "data_limit": data_limit,
                            "tethering": tethering,
                            "benefits": benefits
                        })
                        print(f"   ✅ 수집됨: {plan_name}")
                    except Exception as e:
                        print(f"   ⚠️ 항목 수집 실패: {e}")

                self.final_result[cat_name] = cat_plans

        finally:
            self.driver.quit()
            self.save_to_json()

    def save_to_json(self):
        filename = "result/mplans-result.json"
        output = {
            "company": "LG U+",
            "last_updated": time.strftime("%Y-%m-%d %H:%M:%S"),
            "sub_categories": self.final_result
        }
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"\n💾 저장 완료: {os.path.abspath(filename)}")

if __name__ == "__main__":
    BASE_URL = "https://www.lguplus.com/mobile/plan/mplan/plan-all"
    scraper = LGUplusIntegratedScraper(BASE_URL, headless=True)
    scraper.scrape()