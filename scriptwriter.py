"""AI script generation for short video content."""
import json
import os
from openai import AsyncOpenAI

client = None


def get_client():
    global client
    if not client and os.environ.get("OPENAI_API_KEY"):
        client = AsyncOpenAI()
    return client


async def generate_script(topic: str, style: str = "科普", duration: str = "60秒") -> dict:
    """Generate a video script with scenes, narration, and visual descriptions."""
    c = get_client()
    if not c:
        return _fallback_script(topic)

    try:
        resp = await c.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": f"""你是短视频脚本专家。为{duration}的{style}短视频写脚本。
返回JSON格式：
{{
  "title": "视频标题（吸引眼球）",
  "scenes": [
    {{
      "narration": "旁白文字（20-40字，口语化）",
      "visual": "画面描述（用于生成配图的提示词，20字内）",
      "duration": 8
    }}
  ],
  "tags": ["标签1", "标签2"],
  "description": "视频简介（50字内）"
}}
5-8个场景，总时长约{duration}。只返回JSON。"""},
                {"role": "user", "content": f"主题：{topic}"},
            ],
            temperature=0.8,
        )
        content = resp.choices[0].message.content
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            return json.loads(content[start:end])
    except Exception as e:
        print(f"Script generation failed: {e}")

    return _fallback_script(topic)


def _fallback_script(topic: str) -> dict:
    return {
        "title": f"你不知道的{topic}",
        "scenes": [
            {"narration": f"今天我们来聊一个很多人都忽略的话题：{topic}", "visual": "科技感开场画面", "duration": 6},
            {"narration": "首先，让我们了解一下它的基本概念", "visual": "概念图解", "duration": 7},
            {"narration": "很多人以为自己懂了，但其实只知道表面", "visual": "冰山模型图", "duration": 6},
            {"narration": "举个真实的例子，你就明白了", "visual": "案例展示", "duration": 8},
            {"narration": "所以关键在于，我们要换一个角度思考", "visual": "思维转换图", "duration": 7},
            {"narration": f"记住这三个要点，你就真正掌握了{topic}的精髓", "visual": "总结要点", "duration": 8},
            {"narration": "如果觉得有用，点赞关注，下期更精彩", "visual": "关注引导画面", "duration": 5},
        ],
        "tags": [topic, "知识", "科普"],
        "description": f"用最简单的方式带你理解{topic}的核心",
    }
