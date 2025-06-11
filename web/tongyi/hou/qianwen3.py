from flask import Flask, request, Response
from flask_cors import CORS
from openai import OpenAI
import json

app = Flask(__name__)
# CORS(app)  # 允许跨域请求
# 允许所有源
CORS(app, supports_credentials=True)
client = OpenAI(
    api_key="sk-47a8734764fe4595807514f51070e000",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

@app.route('/chat', methods=['POST'])
def chat():
    data = json.loads(request.data)
    user_message = data.get('message')
    dialog_history = data.get('dialog_history', [])

    # 添加用户消息到对话历史
    dialog_history.append({'role': 'user', 'content': user_message})

    def generate():
        completion = client.chat.completions.create(
            model="qwen-turbo",
            messages=dialog_history,
            stream=True
        )

        full_content = ""
        for chunk in completion:
            if hasattr(chunk.choices[0].delta, 'content'):
                content = chunk.choices[0].delta.content or ""
                full_content += content
                yield f"data: {json.dumps({'content': content})}\n\n"
        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(port=5000)