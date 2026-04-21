import json
import os
import random
import time
from itertools import product, count
from multiprocessing import Pool

from tqdm import tqdm

from llm import deepseek
from prompt_define import DEFINE_SYSTEM_PROMPT, DEFINE_USER_PROMPT

# 生成控制（一次别跑太多，先测试）
MAX_GENERATE = 100  # 测试用，正式可改 100000+
# ==================================================================

# 文件夹初始化
os.makedirs("output", exist_ok=True)
RESULT_PATH = "output/future_words.json"


# -------------------------- 从 ch3500.txt 读取汉字 --------------------------
def load_chars_from_file(file_path="ch3500.txt"):
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

        chars = []
        for c in lines:
            if len(c) == 1 and "\u4e00" <= c <= "\u9fff":
                chars.append(c)

        chars = list(set(chars))  # 去重
        print(f"✅ 从文件读取汉字 {len(chars)} 个")
        return chars
    except Exception as e:
        print(f"读取文件失败：{e}")
        return []


# -------------------------- 步骤2：生成双字组合 --------------------------
def generate_two_char_combinations(chars):
    return [a + b for a, b in product(chars, chars)]


# -------------------------- 步骤3：过滤（去掉现有词+垃圾词） --------------------------
def load_existing_words():
    try:
        with open("existing_words.txt", "r", encoding="utf-8") as f:
            return set([w.strip() for w in f.readlines()])
    except:
        return set()


def filter_word(word, existing_words):
    # 长度必须=2
    if len(word) != 2:
        return False
    # 排除已有词汇
    if word in existing_words:
        return False
    # 排除垃圾助词
    bad = {"的", "了", "着", "过", "吗", "呢", "吧", "啊", "呀", "嘿", "哼", "矣"}
    if word[0] in bad or word[1] in bad:
        return False
    return True


# -------------------------- 步骤4：调用 DeepSeek AI 生成定义+场景 --------------------------
def generate(params):
    word, field = params
    user_prompt = DEFINE_USER_PROMPT.format(word=word, field=field)

    try:
        res_text = deepseek(DEFINE_SYSTEM_PROMPT, user_prompt, temperature=0.5)
        json_data = json.loads(res_text.strip("`").strip("json"))
        return json_data

    except Exception as e:
        print(f"请求失败：{e}")
        return None


# -------------------------- 读取已生成的结果（核心新增） --------------------------
def load_results():
    if os.path.exists(RESULT_PATH):
        try:
            with open(RESULT_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []


# -------------------------- 步骤5：保存结果 --------------------------
def save_results(results):
    with open(RESULT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"💾 已保存：{len(results)} 条 → {RESULT_PATH}")


def auto_save(output_list):
    path = "output/future_words_result.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(output_list, f, ensure_ascii=False, indent=2)
    print(f"✅ 已自动保存 {len(output_list)} 条 → {path}")


# -------------------------- 主流程 --------------------------
def main():
    print("🚀 未来概念词生成器启动...")
    # 1. 读取原来的所有旧数据（直接全部读进内存）
    results = load_results()
    print(f"✅ 已加载旧数据：{len(results)} 条")

    # 2. 把旧词做成集合，方便快速判断
    generated_words = {item["word"] for item in results if "word" in item}

    chars = load_chars_from_file()
    print(f"✅ 加载常用汉字 {len(chars)} 个")

    existing = load_existing_words()
    all_combine = generate_two_char_combinations(chars)
    print(f"✅ 总组合数：{len(all_combine)}")

    candidates = [w for w in all_combine if filter_word(w, existing)]
    print(f"✅ 过滤后候选词：{len(candidates)}")
    random.shuffle(candidates)

    field = "科技创新"
    field = "商业创新"
    field = "工程技术"
    field = "法律"
    params = []
    for word in candidates:
        if len(params) >= MAX_GENERATE:
            break
        if word in generated_words:
            print(f"⏭️  已存在，跳过：{word}")
            continue
        params.append((word, field))

    # ==================== 并行 MAP 调用 ====================
    with Pool(processes=128) as pool:
        new_item_list = pool.map(generate, tqdm(params, total=len(params), desc="定义进度"))

    # 把成功的加入结果
    for i,item in enumerate(new_item_list):
        if item:
            results.append({
                "word": params[i][0],
                "field": field,
                "definition": item["definition"],
                "type": item["type"],
                "category": item["category"],
            })
    save_results(results)

    print("\n🎉 全部生成完成！")


if __name__ == "__main__":
    main()
