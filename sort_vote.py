import csv
import hashlib
import json
import os
from collections import defaultdict
from itertools import combinations
from multiprocessing import Pool

from tqdm import tqdm

from llm import deepseek, MODEL_NAME
from prompt_compare import COMPARE_SYSTEM_PROMPT, COMPARE_USER_PROMPT, save_prompt_archive, get_compare_prompts_hash

# ====================== 你的词汇数据 ======================
RESULT_PATH = "output/future_words.json"
CACHE_DIR = "cache/comparisons"  # 每一个对比存一个文件
# 确保目录存在
os.makedirs(os.path.dirname(RESULT_PATH), exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)
use_cache = True


def load_results():
    if os.path.exists(RESULT_PATH):
        try:
            with open(RESULT_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
    return []


# ====================== 带缓存的调用逻辑 ======================
def get_cache_filename(word_a, word_b):
    """生成唯一的、顺序无关的文件名"""
    # 排序确保 A vs B 和 B vs A 映射到同一个文件
    sorted_pair = sorted([word_a, word_b])
    pair_str = f"{sorted_pair[0]}_vs_{sorted_pair[1]}"

    prompts_str = COMPARE_SYSTEM_PROMPT + COMPARE_USER_PROMPT
    prompts_str = prompts_str.replace("\n", "").replace("\r", "").replace("\t", "").replace(" ", "")
    prompts_hash = hashlib.md5(prompts_str.encode()).hexdigest()

    # 如果文件名包含特殊字符导致系统不支持，可以使用 md5
    # filename = hashlib.md5(pair_str.encode('utf-8')).hexdigest() + ".json"
    return f"{pair_str}_{prompts_hash}.json"


# ====================== 大模型调用 ======================
def llm_compare(pair):
    """
    多进程兼容版本：传入 (a, b) 字典对
    返回：True if pair[0]>pair[1] else False
    """
    a_item, b_item = pair
    word_a = a_item['word']
    word_b = b_item['word']
    # 生成缓存文件名
    cache_file = os.path.join(CACHE_DIR, get_cache_filename(word_a, word_b))

    if use_cache:
        # 1. 检查缓存
        if os.path.exists(cache_file):
            with open(cache_file, "r", encoding="utf-8") as f:
                cache_data = json.load(f)
                winner_word = cache_data.get("winner")
                print(f"【命中缓存】 {word_a} vs {word_b} -> 胜者: {winner_word}")

                if winner_word == word_a:
                    return True
                else:
                    return False

    # 2. 缓存未命中，调用接口
    print(f"【调用接口】 正在对比：{word_a} vs {word_b} ...")
    a_json = json.dumps(a_item, ensure_ascii=False, indent=2)
    b_json = json.dumps(b_item, ensure_ascii=False, indent=2)
    user_prompt = COMPARE_USER_PROMPT.format(a_json=a_json, b_json=b_json)

    try:
        res_text = deepseek(COMPARE_SYSTEM_PROMPT, user_prompt)
        # print(res_text)

        # 3. 解析结果
        winner = "A" if "RESULT: A" in res_text.splitlines()[-1] else "B"
        winner_word = word_a if winner == "A" else word_b

        # 4. 缓存保存
        save_data = {
            "pair": [word_a, word_b],
            "analysis": res_text,
            "winner": winner_word,
            "model": MODEL_NAME
        }
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(save_data, f, ensure_ascii=False, indent=2)

        print(f"🏆 完成：{word_a} vs {word_b} → 胜者：{winner_word}")

        # 返回：(赢的对象, 输的对象)
        if winner == "A":
            return True
        else:
            return False

    except Exception as e:
        print(f"ERROR 比较失败：{e}")
        return True


# ====================== 【多进程投票排序】核心 ======================
def vote_sort(items):
    """
    投票法排序 + 多进程并行调用大模型
    items: 字典列表 [{"word":"xxx", ...}, ...]
    返回：从优到劣排序后的对象列表
    """
    # 1. 生成所有两两对比对
    all_pairs = list(combinations(items, 2))
    total = len(all_pairs)

    # 2. 多进程并行跑！（你要的 Pool！）
    with Pool(processes=128) as pool:
        # results = pool.map(llm_compare, all_pairs)
        results = pool.map(llm_compare, tqdm(all_pairs, total=total, desc="对比进度"))

    # 3. 统计每个对象赢了多少次
    win_count = defaultdict(int)
    for i, first_is_great in enumerate(results):
        if first_is_great:
            win_count[all_pairs[i][0]['word']] += 1
        else:
            win_count[all_pairs[i][1]['word']] += 1

    # 4. 按赢的次数从高到低排序
    sorted_items = sorted(items, key=lambda x: win_count[x['word']], reverse=True)
    for i, item in enumerate(sorted_items):
        sorted_items[i]['win_ratio'] = win_count[item['word']] / (len(items) - 1)
    return sorted_items


# ====================== 执行 ======================
if __name__ == "__main__":
    prompts_hash = get_compare_prompts_hash()
    save_prompt_archive()

    word_list = load_results()
    field = '社会治理'
    # field = '工程技术'
    # field = "商业创新"
    # field = "法律"
    # word_list = [item for item in word_list if item.get('field', '') == field or field in item.get('category', '')]
    word_list = [item for item in word_list if item.get('field', '') == field]
    print(field, len(word_list))

    s, e = 0, 100
    print(s, e)
    word_list = word_list[s:e]
    print(f"✅ 已加载数据：{len(word_list)} 条")

    sorted_list = vote_sort(word_list)
    print("\n\n==================== 最终排序 ====================")
    for i, w in enumerate(sorted_list, 1):
        print(f"{w}")

    path_md = f"排序结果-{field}-{s}_{e}-vote-{prompts_hash}.md"
    path_json = path_md.replace(".md", ".json")

    with open(path_json, "w", encoding="utf-8", newline='') as f:
        json.dump(sorted_list, f, ensure_ascii=False, indent=2)



    with open(path_md, "w", encoding="utf-8") as f:
        f.write("# 概念排序结果（按价值降序）\n\n")
        for idx, item in enumerate(sorted_list, 1):
            f.write(f"{idx}. **{item['word']}**\n")
            f.write(f"     - 领域：{item.get('field', '无')}\n\n")
            f.write(f"     - 子领域：{item.get('category', '无')}\n\n")
            f.write(f"     - 释义：{item.get('definition', '无').replace('\n', '')}\n")
            f.write(f"     - 胜率：{item.get('win_ratio', 0):.2f}\n\n")

    explain_content = "# 概念排序完整推理链（相邻对比解释）\n\n"
    explain_content += f"领域：{field}\n\n"
    explain_content += "## 最终排名（从高到低）\n"
    for idx, item in enumerate(sorted_list, 1):
        explain_content += f"{idx}. {item['word']}\n"
    explain_content += "\n---\n\n"

    # 遍历相邻两两
    for i in range(len(sorted_list) - 1):
        item1 = sorted_list[i]
        item2 = sorted_list[i + 1]
        w1 = item1['word']
        w2 = item2['word']

        explain_content += f"## 第{i + 1}组对比：{w1} vs {w2}\n\n"

        # 读取缓存文件
        cache_fn = get_cache_filename(w1, w2)
        cache_path = os.path.join(CACHE_DIR, cache_fn)

        if os.path.exists(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                analysis = data.get("analysis", "无解释")
                winner = data.get("winner", "")
                explain_content += f"**胜者：{winner}**\n\n"
                explain_content += f"**模型解释：**\n{analysis}\n\n\n"
            except:
                explain_content += "⚠️ 缓存读取失败\n\n"
        else:
            explain_content += "⚠️ 无缓存记录\n\n"

    # 写入推理链文件
    explain_file = f"排序推理链-{field}-{s}_{e}-vote-{prompts_hash}.md"
    with open(explain_file, "w", encoding="utf-8") as f:
        f.write(explain_content)

    print(f"\n✅ 排序推理链已生成：{explain_file}")

