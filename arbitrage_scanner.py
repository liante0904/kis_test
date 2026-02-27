import requests
import json
import os
import time
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

APP_KEY = os.getenv('KIS_APP_KEY')
APP_SECRET = os.getenv('KIS_APP_SECRET')
URL_BASE = os.getenv('KIS_URL_BASE', "https://openapi.koreainvestment.com:9443")
# NXT 전용 URL이 있을 경우 대비 (예: https://openapi.koreainvestment.com:9444)
NXT_URL_BASE = os.getenv('NXT_URL_BASE', URL_BASE)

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

def get_price(token, symbol, market_type='KRX'):
    """KRX 또는 NXT 가격 조회"""
    is_nxt = (market_type == 'NXT')
    base_url = NXT_URL_BASE if is_nxt else URL_BASE
    tr_id = "FHKST03010100" if is_nxt else "FHKST01010100"
    path = "/uapi/domestic-stock/v1/quotations/inquire-ats-price" if is_nxt else "/uapi/domestic-stock/v1/quotations/inquire-price"
    
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {token}",
        "appkey": APP_KEY, "appsecret": APP_SECRET,
        "tr_id": tr_id, "custtype": "P"
    }
    params = {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": symbol}
    
    try:
        res = requests.get(f"{base_url}{path}", headers=headers, params=params)
        data = res.json().get('output', {})
        # NXT의 경우 데이터가 없으면 None 반환
        if not data or data.get('stck_prpr') == "": return None
        return int(data.get('stck_prpr', 0))
    except: return None

def scan_arbitrage(token):
    # 차익거래 대상 주요 종목
    stocks = [
        {"symbol": "005930", "name": "삼성전자"},
        {"symbol": "000660", "name": "SK하이닉스"},
        {"symbol": "005380", "name": "현대차"},
        {"symbol": "068270", "name": "셀트리온"}
    ]
    
    print(f"\n🚀 [2026 KRX vs NXT 실시간 차익거래 스캐너]")
    print("=" * 80)
    print(f"{'종목명':<15} | {'KRX':>12} | {'NXT':>12} | {'기회(원)':>10} | {'수익률(%)':>10}")
    print("-" * 80)

    for s in stocks:
        p_krx = get_price(token, s['symbol'], 'KRX')
        p_nxt = get_price(token, s['symbol'], 'NXT')
        
        if p_krx and p_nxt:
            # KRX에서 사서 NXT에 파는 경우
            diff = p_nxt - p_krx
            profit_rate = (diff / p_krx) * 100
            
            # 실질적 수익 구간 (수수료/세금 고려 약 0.2% 이상)
            signal = "🔥 매수추천" if profit_rate > 0.2 else ""
            
            print(f"{s['name']:<15} | {p_krx:>12,} | {p_nxt:>12,} | {diff:>12,} | {profit_rate:>11.2f}% {signal}")
        else:
            print(f"{s['name']:<15} | {p_krx if p_krx else '-':>12,} | {'-':>12} | {'-':>12} | {'-':>11}")
        
        time.sleep(0.05)
    print("-" * 80)

if __name__ == "__main__":
    token = get_access_token()
    if token:
        scan_arbitrage(token)
    else:
        print("❌ 토큰 발급 실패")
