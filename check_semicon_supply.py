import requests
import json
import os
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

# app.py에서 인증 로직 및 필수 변수 가져오기
try:
    from app import get_access_token, APP_KEY, APP_SECRET, URL_BASE
except ImportError:
    load_dotenv()
    APP_KEY = os.getenv('KIS_APP_KEY')
    APP_SECRET = os.getenv('KIS_APP_SECRET')
    URL_BASE = "https://openapi.koreainvestment.com:9443"
    
    def get_access_token():
        TOKEN_FILE = "token.json"
        if os.path.exists(TOKEN_FILE):
            with open(TOKEN_FILE, 'r') as f:
                token_data = json.load(f)
                expiry = datetime.strptime(token_data['expiry'], '%Y-%m-%d %H:%M:%S')
                if expiry > datetime.now() + timedelta(hours=1):
                    return token_data['access_token']
        headers = {"content-type": "application/json"}
        body = {"grant_type": "client_credentials", "appkey": APP_KEY, "appsecret": APP_SECRET}
        res = requests.post(f"{URL_BASE}/oauth2/tokenP", headers=headers, data=json.dumps(body))
        res_json = res.json()
        if res.status_code == 200 and 'access_token' in res_json:
            token = res_json['access_token']
            expiry_time = (datetime.now() + timedelta(hours=23)).strftime('%Y-%m-%d %H:%M:%S')
            with open(TOKEN_FILE, 'w') as f:
                json.dump({'access_token': token, 'expiry': expiry_time}, f)
            return token
        return None

def safe_int(val):
    """비어있는 값이나 오류 값을 0으로 변환"""
    try:
        if not val or str(val).strip() == "":
            return 0
        return int(float(val))
    except (ValueError, TypeError):
        return 0

def get_investor_data(token, symbol):
    """최근 5거래일간의 외국인/기관 순매수 수량을 합산"""
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {token}",
        "appkey": APP_KEY, "appsecret": APP_SECRET,
        "tr_id": "FHKST01010900", "custtype": "P"
    }
    params = {
        "FID_COND_MRKT_DIV_CODE": "J", 
        "FID_INPUT_ISCD": symbol
    }
    url = f"{URL_BASE}/uapi/domestic-stock/v1/quotations/inquire-investor"
    
    try:
        res = requests.get(url, headers=headers, params=params)
        if res.status_code != 200:
            return None
        
        output = res.json().get('output', [])
        if not output:
            return None
            
        # 최근 5일 데이터 (리스트의 앞부분이 최신)
        recent_data = output[:5]
        
        foreigner_sum = sum(safe_int(d.get('frgn_ntby_qty', 0)) for d in recent_data)
        institution_sum = sum(safe_int(d.get('orgn_ntby_qty', 0)) for d in recent_data)
        current_price = safe_int(output[0].get('stck_clpr', 0))
        
        return {
            "foreigner_sum": foreigner_sum,
            "institution_sum": institution_sum,
            "current_price": current_price
        }
    except Exception as e:
        return None

def run_scan():
    token = get_access_token()
    if not token:
        print("❌ 토큰 발급에 실패했습니다. .env 설정을 확인하세요.")
        return

    # 종목 리스트 최신화 (정확한 종목코드 적용)
    target_stocks = [
        {"symbol": "042700", "name": "한미반도체"},
        {"symbol": "036930", "name": "주성엔지니어링"},
        {"symbol": "084370", "name": "유진테크"},
        {"symbol": "240810", "name": "원익IPS"},
        {"symbol": "039440", "name": "에스티아이"},
        {"symbol": "281820", "name": "케이씨텍"},
        {"symbol": "011930", "name": "신성이엔지"},
        {"symbol": "045100", "name": "한양이엔지"},
        {"symbol": "074600", "name": "원익QnC"},
        {"symbol": "095570", "name": "월덱스"},
        {"symbol": "166090", "name": "하나머티리얼즈"},
        {"symbol": "357780", "name": "솔브레인"},
        {"symbol": "005290", "name": "동진쎄미켐"},
        {"symbol": "014680", "name": "한솔케미칼"},
        {"symbol": "424990", "name": "티이엠씨"},
        {"symbol": "064760", "name": "티씨케이"}
    ]

    results = []
    print(f"\n🔍 [반도체 소부장 수급 분석 - 최근 5거래일 합산]")
    print("=" * 85)
    print(f"{'종목명':<15} | {'현재가':>10} | {'외인매수':>12} | {'기관매수':>12} | {'수급합계':>12}")
    print("-" * 85)

    for stock in target_stocks:
        data = get_investor_data(token, stock['symbol'])
        if data:
            total = data['foreigner_sum'] + data['institution_sum']
            results.append({
                "name": stock['name'],
                "price": data['current_price'],
                "foreigner": data['foreigner_sum'],
                "institution": data['institution_sum'],
                "total": total
            })
        time.sleep(0.1) # TPS 제한 방지

    # 수급 합계 기준 내림차순 정렬
    sorted_results = sorted(results, key=lambda x: x['total'], reverse=True)

    for res in sorted_results:
        # 한글 정렬을 위한 포맷팅 조정
        name_str = res['name'].ljust(15)
        print(f"{name_str} | {res['price']:>10,} | {res['foreigner']:>15,} | {res['institution']:>15,} | {res['total']:>15,}")

    print("=" * 85)
    print("💡 수급합계가 (+)이면서 외국인/기관이 동시에 사는 종목(양매수)을 확인하세요.")

if __name__ == "__main__":
    run_scan()
