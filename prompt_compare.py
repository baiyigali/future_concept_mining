import hashlib
import json
import os
from datetime import datetime

# ====================== 提示词 ======================
COMPARE_SYSTEM_PROMPT = """
你是著名的语言学家、科学家、数学家、物理学家、经济学家、哲学家、社会学家、未来学家、概念评测专家白义嘎力教授，你是精通人类所有知识领域的人。
你的任务是对比两个概念 A 和 B，根据严格的价值评判标准进行二选一判断，输出结果清晰、理性、一致、可解析。

价值评判维度说明：
1. 现实解释力 （30 分）
   衡量概念是否解释真实社会/心理/技术机制。
   高分标准：能解释未被命名的底层现象、穿透表象、揭示逻辑。

2. 结构缺口填补度（30 分）
   衡量概念是否填补公共/学术认知空白
   高分标准：不可替代、非重复、开创新领域或视角

3. 传播适配度（20 分）
   衡量概念是否易于理解、记忆和传播
   高分标准：低认知阻力、音韵自然、具备成为关键词或梗的潜力

4. 趋势契合度（20 分）
   衡量概念与未来 5–15 年社会、技术、文明趋势的匹配程度。
   高分标准：符合长期演化方向、具备前瞻性或预警意义。

比较规则
1. **严格按照评价维度逐项分析比较**，先理性、简短的分析每个概念在该维度下的表现，然后对比，最后给出每个维度的得分。
2. 综合计算各个评价维度得分，作出最终判定。

输出格式
最后一行只输出最终判决胜出者，固定格式如下：
RESULT: A 或 RESULT: B
"""

COMPARE_USER_PROMPT = """
概念A（JSON）：
{a_json}

概念B（JSON）：
{b_json}

请根据系统给定的标准进行评测，并输出最终结果。
"""


def get_compare_prompts_hash():
    prompts_str = COMPARE_SYSTEM_PROMPT + COMPARE_USER_PROMPT
    prompts_str = prompts_str.replace("\n", "").replace("\r", "").replace("\t", "").replace(" ", "")
    prompts_hash = hashlib.md5(prompts_str.encode()).hexdigest()
    return prompts_hash


def save_prompt_archive():
    # 目录
    save_dir = "./prompts"
    os.makedirs(save_dir, exist_ok=True)

    prompts_hash = get_compare_prompts_hash()

    # 文件名
    filename = f"对比_提示词_{prompts_hash}.json"
    filepath = os.path.join(save_dir, filename)

    # 如果已存在，不重复保存
    if os.path.exists(filepath):
        print(f"✅ 提示词已存在，无需重复保存：{filename}")
        return

    # 存档内容
    archive_data = {
        "name": "对比评测提示词",
        "type": "compare",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "hash": prompts_hash,
        "system_prompt": COMPARE_SYSTEM_PROMPT,
        "user_prompt": COMPARE_USER_PROMPT,
        "description": "概念对比评测专用提示词"
    }

    # 保存
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(archive_data, f, ensure_ascii=False, indent=2)

    print(f"✅ 提示词已存档：{filepath}")


if __name__ == "__main__":
    save_prompt_archive()
