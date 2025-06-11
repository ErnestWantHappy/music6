from flask import Flask, request, Response, json
from flask_cors import CORS
import os
from http import HTTPStatus
from dashscope import Application

app = Flask(__name__)
CORS(app, supports_credentials=True)


@app.route('/chat', methods=['POST'])
def chat():
    data = json.loads(request.data)
    user_message = data.get('message')
    dialog_history = data.get('dialog_history', [])

    # 添加用户消息到对话历史
    dialog_history.append({'role': 'user', 'content': user_message})

    def generate():
        response_iterator = Application.call(
            api_key="sk-47a8734764fe4595807514f51070e000",
            app_id='ef8cc1da0f2a49bba1578f3045c2b60e',  # 替换为您的实际应用ID
            prompt=user_message,
            messages=dialog_history,
            stream=True,  # 流式输出
            rag_options={
                "pipeline_ids": ["4ekpxoqy53"],  # 替换为实际的知识库 ID,逗号隔开多个
            },
            incremental_output=True)  # 增量输出


        full_content = ""
        for response in response_iterator:
            if response.status_code != HTTPStatus.OK:
                print(f'request_id={response.request_id}')
                print(f'code={response.status_code}')
                print(f'message={response.message}')
                print(f'请参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/error-code')
                yield f"data: {json.dumps({'error': response.message})}\n\n"
            else:
                content = response.output.text or ""
                full_content += content
                yield f"data: {json.dumps({'content': content})}\n\n"
        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream')


if __name__ == '__main__':
    app.run(port=5000)