from flask import Flask, request, Response
from flask_cors import CORS
from openai import OpenAI
import json

app = Flask(__name__)
# 允许所有源跨域请求
CORS(app, supports_credentials=True)

# 初始化 OpenAI 客户端
client = OpenAI(
    api_key="sk-a2937517150e49378150f591c923d5fe",  # 替换为你的 DeepSeek API 密钥
    base_url="https://api.deepseek.com",            # DeepSeek API 的 base_url
)

@app.route('/chat', methods=['POST'])
def chat():
    data = json.loads(request.data)
    user_message = data.get('message')
    dialog_history = data.get('dialog_history', [])

    # 添加用户消息到对话历史
    dialog_history.append({"role": "user", "content": user_message})

    # 检查并修复 dialog_history，确保消息是交替的
    cleaned_dialog_history = []
    for i, message in enumerate(dialog_history):
        if i == 0 or message["role"] != dialog_history[i - 1]["role"]:
            cleaned_dialog_history.append(message)

    def generate():
        completion = client.chat.completions.create(
            model="deepseek-reasoner",
            messages=cleaned_dialog_history,
            stream=True
        )

        full_content = ""
        for chunk in completion:
            if hasattr(chunk.choices[0].delta, 'reasoning_content'):
                reasoning_content = chunk.choices[0].delta.reasoning_content or ""
                full_content += reasoning_content
                yield f"data: {json.dumps({'content': reasoning_content})}\n\n"
            elif hasattr(chunk.choices[0].delta, 'content'):
                content = chunk.choices[0].delta.content or ""
                full_content += content
                yield f"data: {json.dumps({'content': content})}\n\n"
        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream')

if __name__ == '__main__':
    # 启动 Flask 应用，监听端口 5000
    app.run(port=5000)