from waitress import serve
from qianwen3 import app  # 假设您的 Flask 应用实例名为 app，并且位于 qianwen3.py 文件中

if __name__ == '__main__':
    print("Starting Waitress WSGI server on http://0.0.0.0:5000")
    serve(app, host='0.0.0.0', port=5000)