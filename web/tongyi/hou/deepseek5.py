# main.py
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
import os
import json

from fastapi.responses import StreamingResponse
from starlette.responses import JSONResponse

app = FastAPI()

# 配置CORS，允许所有来源
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化DeepSeek客户端
client = OpenAI(
    api_key="sk-a2937517150e49378150f591c923d5fe",  # 从环境变量读取API密钥
    base_url="https://api.deepseek.com"
)


@app.post("/chat")
async def chat_stream(request: Request):
    data = await request.json()
    messages = data.get("messages", [])
    # 新增消息校验逻辑
    last_role = None
    for msg in messages:
        if msg["role"] == last_role:
            return JSONResponse(
                status_code=400,
                content={"error": "连续的同角色消息"}
            )
        last_role = msg["role"]

    def generate():
        try:
            response = client.chat.completions.create(
                model="deepseek-reasoner",
                messages=messages,
                stream=True
            )

            for chunk in response:
                delta = chunk.choices[0].delta
                print(delta)
                if delta.reasoning_content:
                    # 思考过程
                    yield f"data: {json.dumps({'type': 'thinking', 'content': delta.reasoning_content})}\n\n"
                elif delta.content:
                    # 最终答案
                    yield f"data: {json.dumps({'type': 'answer', 'content': delta.content})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")