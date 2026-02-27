import requests
import json
import os
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

# app.py에서 인증 로직 가져오기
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
        try:
            res_json = res.json()
            if res.status_code == 200 and 'access_token' in res_json:
                token = res_json['access_token']
                expiry_time = (datetime.now() + timedelta(hours=23)).strftime('%Y-%m-%d %H:%M:%S')
                with open(TOKEN_FILE, 'w') as f:
                    json.dump({'access_token': token, 'expiry': expiry_time}, f)
                return token
        except: return None
        return None

def safe_int(val):
    try:
        if not val or str(val).strip() == "": return 0
        return int(float(val))
    except: return 0

def get_detailed_investor_data(token, symbol):
    """최근 5거래일간의 연기금/사모펀드 상세 수급 분석"""
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {token}",
        "appkey": APP_KEY, "appsecret": APP_SECRET,
        "tr_id": "FHKST01010900", "custtype": "P"
    }
    params = {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": symbol}
    url = f"{URL_BASE}/uapi/domestic-stock/v1/quotations/inquire-investor"
    
    try:
        res = requests.get(url, headers=headers, params=params)
        output = res.json().get('output', [])
        if not output: return None
        
        recent_5 = output[:5]
        
        # 주체별 분석 (최근 5일 합산 및 연속성)
        f_sum = sum(safe_int(d['frgn_ntby_qty']) for d in recent_5)
        pnsn_sum = sum(safe_int(d['pnsn_ent_ntby_qty']) for d in recent_5)
        pvt_sum = sum(safe_int(d['pvt_fr_ntby_qty']) for d in recent_5)
        invt_sum = sum(safe_int(d['invt_trst_ntby_qty']) for d in recent_5) # 투신
        
        # 연기금 연속 매수일 (최근 5일 중)
        pnsn_days = [1 for d in recent_5 if safe_int(d['pnsn_ent_ntby_qty']) > 0]
        pnsn_count = len(pnsn_days)
        
        current_price = safe_int(output[0]['stck_clpr'])
        
        return {
            "price": current_price,
            "foreigner": f_sum,
            "pension": pnsn_sum,
            "pension_days": pnsn_count,
            "private": pvt_sum,
            "trust": invt_sum
        }
    except: return None

def main():
    token = get_access_token()
    if not token: return

    # 분석 대상 (반도체 소부장 대장주 + 수급 특징주)
    target_stocks = [
        {"symbol": "042700", "name": "한미반도체"},
        {"symbol": "036930", "name": "주성엔지니어링"},
        {"symbol": "084370", "name": "유진테크"},
        {"symbol": "039440", "name": "에스티아이"},
        {"symbol": "281820", "name": "케이씨텍"},
        {"symbol": "011930", "name": "신성이엔지"},
        {"symbol": "045100", "name": "한양이엔지"},
        {"symbol": "074600", "name": "원익QnC"},
        {"symbol": "095570", "name": "월덱스"},
        {"symbol": "014680", "name": "한솔케미칼"},
        {"symbol": "064760", "name": "티씨케이"},
        {"symbol": "424990", "name": "티이엠씨"},
        {"symbol": "000660", "name": "SK하이닉스"}
    ]

    print(f"
💎 [반도체 소부장 세부 수급 분석 - 최근 5거래일]")
    print("=" * 110)
    print(f"{'종목명':<14} | {'현재가':>10} | {'외국인':>12} | {'연기금(일)':>15} | {'사모펀드':>12} | {'투신':>12}")
    print("-" * 110)

    results = []
    for stock in target_stocks:
        data = get_detailed_investor_data(token, stock['symbol'])
        if data:
            results.append({"name": stock['name'], **data})
        time.sleep(0.05)

    # 연기금 매수 합계 기준 정렬
    sorted_res = sorted(results, key=lambda x: x['pension'], reverse=True)

    for r in sorted_res:
        pnsn_info = f"{r['pension']:,} ({r['pension_days']}일)"
        name_str = r['name'][:14].ljust(14)
        print(f"{name_str} | {r['price']:>12,} | {r['foreigner']:>15,} | {pnsn_info:>18} | {r['private']:>15,} | {r['trust']:>15,}")

    print("=" * 110)
    print("💡 연기금(일)은 최근 5거래일 중 매수일수입니다. (4일 이상 매수 시 강력한 추세로 판단)")

if __name__ == "__main__":
    main()
