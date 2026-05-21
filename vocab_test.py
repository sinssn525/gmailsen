import random
import sys
from pathlib import Path

sys.path.insert(0, r"C:\Users\sinss\AppData\Local\Programs\Python\Python311\Lib\site-packages")

try:
    from openpyxl import load_workbook
except ImportError:
    print("错误：未安装 openpyxl。请运行：pip install openpyxl")
    sys.exit(1)


def load_words(excel_path: str):
    """从 Excel 中读取单词列表。"""
    if not Path(excel_path).exists():
        print(f"错误：找不到文件 {excel_path}")
        sys.exit(1)

    wb = load_workbook(excel_path, data_only=True)
    ws = wb.active

    words = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or len(row) < 3:
            continue
        english, chinese, word_type = row[0], row[1], row[2]
        if english is None or chinese is None:
            continue
        words.append((str(english).strip(), str(chinese).strip(), str(word_type).strip() if word_type else ""))

    return words


def select_questions(words, total=40, new_count=20):
    """按策略抽取题目并随机打乱顺序。"""
    if len(words) == 0:
        return []

    if len(words) <= total:
        questions = words[:]
        random.shuffle(questions)
        return questions

    split_index = len(words) // 2
    new_words = words[split_index:]
    old_words = words[:split_index]

    actual_new = min(new_count, len(new_words))
    actual_old = min(total - actual_new, len(old_words))

    if actual_new + actual_old < total and len(new_words) > actual_new:
        actual_new = min(total, len(new_words))
        actual_old = min(total - actual_new, len(old_words))

    selected = random.sample(new_words, actual_new) + random.sample(old_words, actual_old)
    random.shuffle(selected)
    return selected


def run_test(questions):
    """命令行交互测试主循环。"""
    correct = 0
    wrong = []
    total = len(questions)
    points_per_question = 100 / total if total > 0 else 0

    print(f"\n===== 单词测试开始，共 {total} 题，满分 100 分 =====\n")

    for i, (english, chinese, word_type) in enumerate(questions, 1):
        print(f"第 {i}/{total} 题")
        print(f"中文释义：{chinese}")
        if word_type:
            print(f"词性提示：{word_type}")
        answer = input("请输入英文单词：").strip()

        if answer.lower() == english.lower():
            print("回答正确！\n")
            correct += 1
        else:
            print(f"回答错误！正确答案是：{english}\n")
            wrong.append((english, chinese, word_type, answer))

    score = round(correct * points_per_question, 1)
    return score, wrong, correct, total


def show_results(score, wrong, correct, total):
    """展示测试结果。"""
    print("\n===== 测试结果 =====")
    print(f"得分：{score} / 100")
    print(f"正确：{correct} 题 / {total} 题")
    print(f"正确率：{correct / total * 100:.1f}%\n")

    if wrong:
        print("----- 错题回顾 -----")
        for english, chinese, word_type, user_answer in wrong:
            type_str = f"[{word_type}]" if word_type else ""
            print(f"  {chinese} {type_str} => 正确答案：{english}，你的答案：{user_answer or '(空)'}")
        print()


def main():
    excel_path = input("请输入单词本 Excel 文件路径（默认 words.xlsx）：").strip()
    if not excel_path:
        excel_path = "words.xlsx"

    words = load_words(excel_path)
    print(f"成功加载 {len(words)} 个单词。")

    questions = select_questions(words)
    if not questions:
        print("单词数量不足，无法生成测试。请先在 Excel 中添加单词。")
        return

    score, wrong, correct, total = run_test(questions)
    show_results(score, wrong, correct, total)


if __name__ == "__main__":
    main()
