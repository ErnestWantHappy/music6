from flask import Flask, request, jsonify
import requests
import base64
import os
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # 启用CORS，允许前端跨域请求

API_KEY = "Qrfj8o78qd1lNmZr561vYSKr"
SECRET_KEY = "6WKTlP7V2EenkfTXzmIvcS73fQI9HRoZ"

@app.route('/recognize', methods=['POST'])
def recognize_image():
    # 检查是否有文件上传
    if 'image' not in request.files:
        return jsonify({'error': '没有上传图片'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': '没有选择图片'}), 400
    
    # 读取上传的图片文件
    image_data = base64.b64encode(file.read())
    
    # 获取access_token
    url = f"https://aip.baidubce.com/rest/2.0/image-classify/v2/advanced_general?access_token={get_access_token()}"
    
    # 构建请求数据
    payload = {
        "image": image_data
    }
    headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json'
    }
    
    # 发送请求到百度API
    response = requests.post(url, headers=headers, data=payload)
    result = response.json()
    
    return jsonify(result)

def get_access_token():
    """
    使用 AK,SK 生成鉴权签名Access Token
    :return: access_token,或是None(如果错误)
    """
    url = "https://aip.baidubce.com/oauth/2.0/token"
    params = {"grant_type": "client_credentials", "client_id": API_KEY, "client_secret": SECRET_KEY}
    return str(requests.post(url, params=params).json().get("access_token"))

if __name__ == '__main__':
    app.run(debug=True, port=5000)