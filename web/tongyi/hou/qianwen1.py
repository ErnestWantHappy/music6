import os #os是 Python 中用于导入内置模块 os 的语句。os 模块提供了与操作系统交互的功能
from openai import OpenAI

try:
    # 初始化OpenAI客户端，用于与阿里云的DashScope API进行通信
    # 传入API密钥和基础URL，其中API密钥可从环境变量中获取或直接在代码中指定
    client = OpenAI(
        # 若没有配置环境变量，请用百炼API Key将下行替换为：api_key="sk-xxx",
        # api_key=os.getenv("DASHSCOPE_API_KEY"),
        api_key="sk-47a8734764fe4595807514f51070e000",
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    # 创建聊天补全对象，指定使用模型和对话消息
    # 模型"qwen-plus"是阿里云提供的一个预训练语言模型
    # 对话消息包括系统角色的设定和用户提出的问题
    completion = client.chat.completions.create(
        model="qwen-turbo",  # 模型列表：https://help.aliyun.com/zh/model-studio/getting-started/models
        messages=[
            {'role': 'system', 'content': 'You are a helpful assistant.'},
            {'role': 'user', 'content': '你是谁？'}
            ],
    stream = True
    )
    full_content = ""
    print("流式输出内容为：")
    for chunk in completion:
        full_content += chunk.choices[0].delta.content
        print(chunk.choices[0].delta.content)
    print(f"完整内容为：{full_content}")
except Exception as e:
    # 捕获异常并打印错误信息，帮助调试和解决问题
    print(f"错误信息：{e}")
    print("请参考文档：https://help.aliyun.com/zh/model-studio/developer-reference/error-code")