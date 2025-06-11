# app.py
from flask import Flask, request, Response, json
from flask_cors import CORS
from openai import OpenAI

app = Flask(__name__)
CORS(app, supports_credentials=True)

client = OpenAI(
    api_key="sk-a2937517150e49378150f591c923d5fe",
    base_url="https://api.deepseek.com"
)


def validate_messages(messages):
    """确保消息交替出现"""
    cleaned = []
    for i, msg in enumerate(messages):
        if i == 0 or msg["role"] != messages[i - 1]["role"]:
            cleaned.append(msg)
    return cleaned


@app.route('/chat', methods=['POST'])
def chat():
    data = json.loads(request.data)
    dialog_history = validate_messages(data.get('dialog_history', []))
    new_message = {"role": "user", "content": data['message']}
    dialog_history.append(new_message)

    def generate():
        response = client.chat.completions.create(
            model="deepseek-reasoner",
            messages=dialog_history,
            stream=True
        )

        reasoning = ""
        answer = ""
        has_sent_answer = False

        for chunk in response:
            # 先收集思考过程
            if hasattr(chunk.choices[0].delta, 'reasoning_content'):
                reasoning += chunk.choices[0].delta.reasoning_content or ""
                yield f"data: {json.dumps({'type': 'reasoning', 'content': reasoning})}\n\n"

            # 后收集正式回答
            if hasattr(chunk.choices[0].delta, 'content'):
                answer += chunk.choices[0].delta.content or ""
                if not has_sent_answer and reasoning:
                    yield f"data: {json.dumps({'type': 'divider'})}\n\n"
                    has_sent_answer = True
                yield f"data: {json.dumps({'type': 'answer', 'content': answer})}\n\n"

        yield "data: [DONE]\n\n"

    return Response(generate(), mimetype='text/event-stream')


if __name__ == '__main__':
    app.run(port=5000)