import requests, json, os
from dotenv import load_dotenv

load_dotenv()
APP_KEY = os.getenv('KIS_APP_KEY')
APP_SECRET = os.getenv('KIS_APP_SECRET')
URL_BASE = "https://openapi.koreainvestment.com:9443"

def get_token():
    res = requests.post(f"{URL_BASE}/oauth2/tokenP", json={"grant_type": "client_credentials", "appkey": APP_KEY, "appsecret": APP_SECRET})
    return res.json().get('access_token')

token = get_token()

def test_api(tr_id, url_path, params):
    headers = {"authorization": f"Bearer {token}", "appkey": APP_KEY, "appsecret": APP_SECRET, "tr_id": tr_id, "custtype": "P"}
    res = requests.get(f"{URL_BASE}{url_path}", headers=headers, params=params)
    print(f"TR_ID: {tr_id}, URL: {url_path} -> Code: {res.status_code}, Msg: {res.json().get('msg1')}")

test_api("HHDFS76200200", "/uapi/overseas-price/v1/quotations/price", {"AUTH": "", "EXCD": "NAS", "SYMB": "AAPL"})
test_api("HHDFS76240301", "/uapi/overseas-price/v1/quotations/dailyprice", {"AUTH": "", "EXCD": "NAS", "SYMB": "AAPL", "GUBN": "0", "BYMD": "", "MODP": "N"})
