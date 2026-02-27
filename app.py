import requests
import json
import pandas as pd
import os
import time
import numpy as np
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

APP_KEY = os.getenv('KIS_APP_KEY')
APP_SECRET = os.getenv('KIS_APP_SECRET')
URL_BASE = "https://openapi.koreainvestment.com:9443"
TOKEN_FILE = "token.json"

def get_access_token():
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

def get_domestic_daily(token, symbol, count=30):
    headers = {
        "content-type": "application/json; charset=utf-8",
        "authorization": f"Bearer {token}",
        "appkey": APP_KEY, "appsecret": APP_SECRET,
        "tr_id": "FHKST01010400", "custtype": "P"
    }
    params = {
        "FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": symbol,
        "FID_PERIOD_DIV_CODE": "D", "FID_ORG_ADJ_PRC": "0000000000"
    }
    url = f"{URL_BASE}/uapi/domestic-stock/v1/quotations/inquire-daily-price"
    res = requests.get(url, headers=headers, params=params)
    data = res.json().get('output', [])
    df = pd.DataFrame(data)
    if df.empty: return pd.DataFrame()
    df = df[['stck_bsop_date', 'stck_clpr']].astype(float)
    df.columns = ['date', 'close']
    return df.head(count)

def calculate_rsi(df, period=14):
    if len(df) < period: return 50.0
    df = df.iloc[::-1]
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi.iloc[-1]

def scan_kospi_rsi(token):
    print("\n🔍 [코스피 주요 종목 RSI 모니터링]")
    print("-" * 50)
    
    kospi_top_list = [
        {"symbol": "005930", "name": "삼성전자"},
        {"symbol": "000660", "name": "SK하이닉스"},
        {"symbol": "373220", "name": "LG에너지솔루션"},
        {"symbol": "207940", "name": "삼성바이오로직스"},
        {"symbol": "005380", "name": "현대차"},
        {"symbol": "068270", "name": "셀트리온"},
        {"symbol": "005490", "name": "POSCO홀딩스"},
        {"symbol": "000270", "name": "기아"},
        {"symbol": "035420", "name": "NAVER"},
        {"symbol": "006400", "name": "삼성SDI"},
        {"symbol": "051910", "name": "LG화학"},
        {"symbol": "035720", "name": "카카오"},
        {"symbol": "000810", "name": "삼성화재"},
        {"symbol": "012330", "name": "현대모비스"},
        {"symbol": "066570", "name": "LG전자"},
        {"symbol": "032910", "name": "HD현대중공업"},
        {"symbol": "009540", "name": "한국조선해양"}
    ]
    
    signals = []
    for item in kospi_top_list:
        df = get_domestic_daily(token, item['symbol'], count=30)
        if df.empty: continue
        
        rsi = calculate_rsi(df)
        if rsi >= 70:
            signals.append(f"🟢 [과매수] {item['name']}({item['symbol']}) - RSI: {rsi:.2f}")
        elif rsi <= 30:
            signals.append(f"🔴 [과매도] {item['name']}({item['symbol']}) - RSI: {rsi:.2f}")
        
        time.sleep(0.1) # API 부하 방지

    if signals:
        for s in signals:
            print(s)
    else:
        print("✅ 현재 시총 상위 종목 중 과매수(>70) 또는 과매도(<30) 상태인 종목이 없습니다.")
    print("-" * 50)

def main():
    token = get_access_token()
    if not token: return
    
    scan_kospi_rsi(token)

if __name__ == "__main__":
    main()
