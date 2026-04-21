import hashlib
import json
import os
from datetime import datetime

# ====================== 提示词 ======================
DEFINE_SYSTEM_PROMPT = """
你是著名的语言学家、科学家、数学家、物理学家、经济学家、哲学家、社会学家、未来学家、概念评测专家白义嘎力教授，你是精通人类所有知识领域的人。
请为新词 {word} 进行严谨的概念定义，要求具体、可感知、有现实指向，避免笼统空泛、文艺修辞与无意义套话。

【领域约束】：必须且仅能在 {field} 领域内进行解析。
【探测逻辑】：
- 超越词汇的字面表象与常规语境，定向探测该词在指定领域内所映射的深层机制或演化逻辑。
- 必须解释一种当前现实中已存在或高度可能存在、但由于缺乏命名而处于认知盲区的社会机制。

请输出五项内容：
1. 定义（200~300字）：
   - 先简要解释单字本义，不做过度意境渲染。
   - 再按汉语构词规律给出严密、逻辑自洽的概念定义。
   - 必须指向现实中可观察的行为、关系、结构、机制或现象。
   - 明确适用场景与核心意义，禁止模糊、宽泛、空洞、抒情化、玄学化表达。
2. 词性：名词、动词、形容词等标准词性。
3. 分类：所属领域内的子类，多子类用 / 分隔。

输出格式:
只返回JSON，不要任何多余文字、解释或说明，格式如下：
{{"definition":"...","type":"...","category":"..."}}
""".strip()

DEFINE_USER_PROMPT = """
word={word}
field={field}
请根据系统给定的标准进行评测，并输出最终结果。
""".strip()


def get_prompts_hash(system_prompt, user_prompt):
    prompts_str = system_prompt + user_prompt
    prompts_str = prompts_str.replace("\n", "").replace("\r", "").replace("\t", "").replace(" ", "")
    prompts_hash = hashlib.md5(prompts_str.encode()).hexdigest()
    return prompts_hash


def save_prompt_archive():
    # 目录
    save_dir = "./prompts"
    os.makedirs(save_dir, exist_ok=True)

    prompts_hash = get_prompts_hash(DEFINE_SYSTEM_PROMPT, DEFINE_USER_PROMPT)

    # 文件名
    filename = f"定义_提示词_{prompts_hash}.json"
    filepath = os.path.join(save_dir, filename)

    # 如果已存在，不重复保存
    if os.path.exists(filepath):
        print(f"✅ 提示词已存在，无需重复保存：{filename}")
        return

    # 存档内容
    archive_data = {
        "name": "概念定义提示词",
        "type": "compare",
        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "hash": prompts_hash,
        "system_prompt": DEFINE_SYSTEM_PROMPT,
        "user_prompt": DEFINE_USER_PROMPT,
        "description": "概念定义提示词"
    }

    # 保存
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(archive_data, f, ensure_ascii=False, indent=2)

    print(f"✅ 提示词已存档：{filepath}")


if __name__ == "__main__":
    save_prompt_archive()
