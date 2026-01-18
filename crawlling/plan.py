import json
import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

def refine_to_hierarchical_structure(raw_json, integrated_data):
    plan_list = raw_json.get("pricePlanList", [])
    
    if "category_name" not in integrated_data:
        integrated_data.update({
            "category_name": "모바일 요금제",
            "url_source": "mobile",
            "group_categories": []
        })

    for plan in plan_list:
        menu_info = plan.get('mblPpExhiMenu', {})
        path_names = [n.strip() for n in menu_info.get('pathNm', '').split('>')]
        # 예: /mobile/plan/mplan/2nd-device/lte-tablet -> ['mobile', 'plan', 'mplan', '2nd-device', 'lte-tablet']
        path_slugs = [s for s in menu_info.get('menuEngNmPath', '').split('/') if s]
        
        if len(path_names) < 3: continue

        # --- 2단계: Group Category 영문명 추출 로직 강화 ---
        g_name = path_names[1]
        group = next((item for item in integrated_data["group_categories"] if item["category_name"] == g_name), None)
        
        if not group:
            # 🎯 고도화된 영문명 추출 전략
            # 상세카테고리 영문명(mblUrcMenuEngNm)의 바로 직전 슬러그를 가져오거나, 
            # 특정 기준점(mplan, plan) 다음의 슬러그를 가져옵니다.
            g_url = "etc"
            detailed_eng = menu_info.get('mblUrcMenuEngNm', '')
            
            if detailed_eng in path_slugs:
                target_idx = path_slugs.index(detailed_eng)
                if target_idx > 0:
                    g_url = path_slugs[target_idx - 1] # 상세 카테고리 바로 앞 단어
            elif "mplan" in path_slugs:
                mplan_idx = path_slugs.index("mplan")
                if len(path_slugs) > mplan_idx + 1:
                    g_url = path_slugs[mplan_idx + 1]
            elif len(path_slugs) >= 2:
                # 위 조건이 다 안맞으면 경로의 중간 지점이라도 가져옴
                g_url = path_slugs[min(len(path_slugs)-2, 3)]

            group = {
                "category_name": g_name,
                "url_source": g_url,
                "detailed_categories": []
            }
            integrated_data["group_categories"].append(group)

        # --- 3단계: Detailed Category ---
        d_name = path_names[2]
        detail = next((item for item in group["detailed_categories"] if item["category_name"] == d_name), None)
        if not detail:
            detail = {
                "category_name": d_name,
                "url_source": menu_info.get('mblUrcMenuEngNm') or path_slugs[-1],
                "plans": []
            }
            group["detailed_categories"].append(detail)

        # 4단계: 상품 추가
        plan_id = plan.get('urcMblPpCd')
        if not any(p['id'] == plan_id for p in detail["plans"]):
            specs = {info.get('urcMblProdPpMajrItemCdNm'): f"{info.get('mblProdPpScrnOfqnNm', '')} {info.get('mblProdPpOfqnCntn', '')}".strip() 
                     for info in plan.get('mblPpExhiMajrInfoList', [])}
            
            detail["plans"].append({
                "id": plan_id,
                "name": plan.get('mblProdPpNm'),
                "price": {"base": plan.get('urcPpBasfAmt'), "final": plan.get('finalDcntAmt')},
                "specs": specs,
                "url": f"https://www.lguplus.com{menu_info.get('menuEngNmPath')}/{plan_id}"
            })

def capture_all_pages():
    target_urls = [
        "https://www.lguplus.com/mobile/plan/mplan/plan-all",
        "https://www.lguplus.com/mobile/plan/mplan/direct",
        "https://www.lguplus.com/mobile/plan/mplan/2nd-device",
        "https://www.lguplus.com/mobile/plan/mplan/dual"
    ]
    
    options = Options()
    options.add_argument("--headless=new")
    options.set_capability("goog:loggingPrefs", {"performance": "ALL"})
    driver = webdriver.Chrome(options=options)
    
    service_root = {}

    try:
        for url in target_urls:
            print(f"🌐 데이터 수집 중: {url}")
            driver.get(url)
            time.sleep(10)
            
            logs = driver.get_log("performance")
            for entry in logs:
                log = json.loads(entry["message"])["message"]
                if log["method"] == "Network.responseReceived":
                    resp_url = log["params"]["response"]["url"]
                    # all:get 또는 list:get 응답 캡처
                    if "mblppexhi/v2/all:get" in resp_url or "mblppexhi/v2/list:get" in resp_url:
                        request_id = log["params"]["requestId"]
                        try:
                            body = driver.execute_cdp_cmd("Network.getResponseBody", {"requestId": request_id})
                            refine_to_hierarchical_structure(json.loads(body["body"]), service_root)
                        except: continue

        # 최종 저장
        final_json = {
            "company": "LG U+",
            "last_updated": time.strftime("%Y-%m-%d %H:%M:%S"),
            "service_category": service_root
        }

        os.makedirs('result', exist_ok=True)
        with open('result/mplan_data.json', 'w', encoding='utf-8') as f:
            json.dump(final_json, f, ensure_ascii=False, indent=2)
            
        print("\n✅ 최적화된 계층형 데이터 생성이 완료되었습니다: result/mplan_data.json")

    finally:
        driver.quit()

if __name__ == "__main__":
    capture_all_pages()