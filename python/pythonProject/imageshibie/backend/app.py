# encoding:utf-8
import requests
import json


def main():
        
    url = "https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id=Qrfj8o78qd1lNmZr561vYSKr&client_secret=6WKTlP7V2EenkfTXzmIvcS73fQI9HRoZ"
    
    payload = ""
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    response = requests.request("POST", url, headers=headers, data=payload)
    
    print(response.text)
    

if __name__ == '__main__':
    main()

request_url = "https://aip.baidubce.com/api/v1/solution/direct/imagerecognition/combination"
params = {
    "imgUrl": "https://aip.bdstatic.com/portal-pc-node/dist/1591263471100/images/technology/imagerecognition/general/1.jpg",
    "scenes": ["animal", "plant", "ingredient", "dishs", "red_wine", "currency", "landmark"]
}
access_token = '[调用鉴权接口获取的token]'
request_url = request_url + "?access_token=" + access_token
headers = {'content-type': 'application/json'}
response = requests.post(request_url, data=params, headers=headers)
if response:
    print (response.json())