import requests

CALDERA_SERVER = "http://192.168.116.135:8888"
USERNAME = "red"
PASSWORD = "admin"

def get_session():
    # if health_check().get("error") is None:
    #     return 
    session = requests.Session()

    login_data = {
        'username': USERNAME,
        'password': PASSWORD
    }

    resp = session.post(f"{CALDERA_SERVER}/enter", data=login_data)
    resp.raise_for_status()

    return session.cookies.get_dict()


def health_check():
    cookies = get_session()
    response = requests.get(f"{CALDERA_SERVER}/api/v2/health", cookies=cookies)
    if response.status_code == 200:
        return response.json()
    else:
        return {"error": "Health check failed"}, response.status_code




def create_adversary(data):
    cookies = get_session()
    
    response = requests.post(f"{CALDERA_SERVER}/api/v2/adversaries", json=data, cookies=cookies)
    
    if response.status_code == 200:
        return response.json()
    else:
        return {"error": "Failed to create adversary"}, response.status_code