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

def get_target_stocks():
    """코스피 시총 상위 주요 50개 종목 리스트"""
    return [
        {"symbol": "005930", "name": "삼성전자"}, {"symbol": "000660", "name": "SK하이닉스"},
        {"symbol": "373220", "name": "LG에너지솔루션"}, {"symbol": "207940", "name": "삼성바이오로직스"},
        {"symbol": "005380", "name": "현대차"}, {"symbol": "068270", "name": "셀트리온"},
        {"symbol": "000270", "name": "기아"}, {"symbol": "005490", "name": "POSCO홀딩스"},
        {"symbol": "035420", "name": "NAVER"}, {"symbol": "006400", "name": "삼성SDI"},
        {"symbol": "051910", "name": "LG화학"}, {"symbol": "035720", "name": "카카오"},
        {"symbol": "000810", "name": "삼성화재"}, {"symbol": "012330", "name": "현대모비스"},
        {"symbol": "066570", "name": "LG전자"}, {"symbol": "032910", "name": "HD현대중공업"},
        {"symbol": "009540", "name": "HD한국조선해양"}, {"symbol": "003550", "name": "LG"},
        {"symbol": "033780", "name": "KT&G"}, {"symbol": "000100", "name": "유한양행"},
        {"symbol": "010130", "name": "고려아연"}, {"symbol": "015760", "name": "한국전력"},
        {"symbol": "034220", "name": "LG디스플레이"}, {"symbol": "018260", "name": "삼성에스디에스"},
        {"symbol": "032640", "name": "LG유플러스"}, {"symbol": "011070", "name": "LG이노텍"},
        {"symbol": "000720", "name": "현대건설"}, {"symbol": "047050", "name": "포스코인터내셔널"},
        {"symbol": "009150", "name": "삼성전기"}, {"symbol": "086790", "name": "하나금융지주"},
        {"symbol": "055550", "name": "신한지주"}, {"symbol": "105560", "name": "KB금융"},
        {"symbol": "000030", "name": "우리금융지주"}, {"symbol": "005935", "name": "삼성전자우"},
        {"symbol": "028260", "name": "삼성물산"}, {"symbol": "010140", "name": "삼성중공업"},
        {"symbol": "001570", "name": "금양"}, {"symbol": "034730", "name": "SK"},
        {"symbol": "096770", "name": "SK이노베이션"}, {"symbol": "011200", "name": "HMM"},
        {"symbol": "024110", "name": "기업은행"}, {"symbol": "078930", "name": "GS"},
        {"symbol": "004020", "name": "현대제철"}, {"symbol": "000120", "name": "CJ대한통운"},
        {"symbol": "021240", "name": "코웨이"}, {"symbol": "097950", "name": "CJ제일제당"},
        {"symbol": "011170", "name": "롯데케미칼"}, {"symbol": "006800", "name": "미래에셋증권"},
        {"symbol": "005830", "name": "DB손해보험"}, {"symbol": "016360", "name": "삼성증권"}
    ]

def analyze_trend(token, symbol, name):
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
        
        recent_10 = output[:10]
        f_days = [1 for d in recent_10 if safe_int(d['frgn_ntby_qty']) > 0]
        f_sum = sum(safe_int(d['frgn_ntby_qty']) for d in recent_10)
        i_days = [1 for d in recent_10 if safe_int(d['orgn_ntby_qty']) > 0]
        i_sum = sum(safe_int(d['orgn_ntby_qty']) for d in recent_10)
        
        recent_5 = output[:5]
        f_days_5 = [1 for d in recent_5 if safe_int(d['frgn_ntby_qty']) > 0]
        i_days_5 = [1 for d in recent_5 if safe_int(d['orgn_ntby_qty']) > 0]

        is_f_trend = (len(f_days) >= 7 or len(f_days_5) >= 4) and f_sum > 0
        is_i_trend = (len(i_days) >= 7 or len(i_days_5) >= 4) and i_sum > 0
        
        if is_f_trend or is_i_trend:
            t_type = "양매수" if is_f_trend and is_i_trend else "외인" if is_f_trend else "기관"
            return {
                "name": name, "symbol": symbol, "price": safe_int(output[0]['stck_clpr']),
                "f_score": f"{len(f_days)}/10", "f_sum": f_sum,
                "i_score": f"{len(i_days)}/10", "i_sum": i_sum,
                "type": t_type
            }
    except: return None
    return None

def main():
    print("\n🚀 코스피 주요 50개 종목 수급 추세 스캔 시작...")
    token = get_access_token()
    if not token: return
    
    stocks = get_target_stocks()
    results = []
    for stock in stocks:
        res = analyze_trend(token, stock['symbol'], stock['name'])
        if res: results.append(res)
        time.sleep(0.05)

    sorted_res = sorted(results, key=lambda x: x['f_sum'] + x['i_sum'], reverse=True)

    print("\n🔥 [주요 대형주 수급 추세 매수 종목 (최근 10일 분석)]")
    print("=" * 100)
    print(f"{'종목명':<15} | {'구분':<5} | {'현재가':>10} | {'외인(매수일)':>18} | {'기관(매수일)':>18}")
    print("-" * 100)
    
    for r in sorted_res[:20]:
        f_info = f"{r['f_sum']:,} ({r['f_score']})"
        i_info = f"{r['i_sum']:,} ({r['i_score']})"
        print(f"{r['name'][:15]:<15} | {r['type']:<5} | {r['price']:>12,} | {f_info:>20} | {i_info:>20}")
    
    print("=" * 100)
    print("💡 최근 10거래일 중 7일 이상 혹은 5거래일 중 4일 이상 매수 추세인 종목입니다.")

if __name__ == "__main__":
    main()
