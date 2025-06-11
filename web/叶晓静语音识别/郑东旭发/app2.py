import requests
import base64

API_KEY = "Qrfj8o78qd1lNmZr561vYSKr"
SECRET_KEY = "6WKTlP7V2EenkfTXzmIvcS73fQI9HRoZ"

def main():
    # 获取access_token
    url = "https://aip.baidubce.com/rest/2.0/image-classify/v2/advanced_general?access_token=" + get_access_token()
    
    # 读取图片文件
    image_path = "1.jpg"  # 替换为你的图片路径
    with open(image_path, 'rb') as f:
        image_data = base64.b64encode(f.read())
    
    # 构建请求数据
    payload = {
        "image": image_data
    }
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json'
    }
    
    # 发送请求
    response = requests.request("POST", url, headers=headers, data=payload)
    
    print(response.text)
    

def get_access_token():
    """
    使用 AK,SK 生成鉴权签名Access Token
    :return: access_token,或是None(如果错误)
    """
    url = "https://aip.baidubce.com/oauth/2.0/token"
    params = {"grant_type": "client_credentials", "client_id": API_KEY, "client_secret": SECRET_KEY}
    return str(requests.post(url, params=params).json().get("access_token"))

if __name__ == '__main__':
    main()
