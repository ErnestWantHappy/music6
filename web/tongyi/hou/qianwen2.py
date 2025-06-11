import os
from openai import OpenAI

# 初始化对话历史列表，用于存储系统、用户和助手的对话信息
dialog_history = [
    {'role': 'system', 'content': 'You are a helpful assistant.'}
]

# 初始化OpenAI客户端
client = OpenAI(
    api_key="sk-47a8734764fe4595807514f51070e000",
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

"""
   发送消息并处理响应。
   参数：
   - client: OpenAI客户端实例，用于发送消息。
   - message: 用户输入的消息。
   - dialog_history: 对话历史列表，记录对话的上下文。

   此函数将用户消息添加到对话历史中，发送消息给OpenAI的聊天模型，
   并将模型的流式输出内容打印出来，最后将完整的回答内容添加到对话历史中。
"""
def send_message(client, message, dialog_history):
    # 添加用户消息到对话历史
    dialog_history.append({'role': 'user', 'content': message})

    # 创建聊天补全对象
    completion = client.chat.completions.create(
        model="qwen-turbo",
        messages=dialog_history,
        stream=True
    )

    full_content = ""
    print("流式输出内容为：")
    for chunk in completion:
        #hasattr()用于检查chunk.choices[0].delta对象是否具有名为'content'的属性。
        if hasattr(chunk.choices[0].delta, 'content'):
            full_content += chunk.choices[0].delta.content
            print(chunk.choices[0].delta.content)
    print(f"完整内容为：{full_content}")

    # 将助手的回答添加到对话历史
    dialog_history.append({'role': 'assistant', 'content': full_content})


try:
    while True:
        # 获取用户输入
        user_input = input("请输入您的问题（或输入'exit'退出）：")

        if user_input.lower() == 'exit':
            print("对话结束。")
            break

        # 发送消息并获取回复
        send_message(client, user_input, dialog_history)

except Exception as e:
    print(f"错误信息：{e}")
    print("请参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/error-code")