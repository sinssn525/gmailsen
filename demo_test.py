import random
import sys
sys.path.insert(0, r"C:\Users\sinss\AppData\Local\Programs\Python\Python311\Lib\site-packages")
sys.path.insert(0, r"D:\Ryan-CC")

from vocab_test import load_words, select_questions

words = load_words(r"D:\Ryan-CC\words.xlsx")
questions = select_questions(words)

correct = 0
wrong = []
total = len(questions)
points_per_question = 100 / total

print(f"\n===== 单词测试开始，共 {total} 题，满分 100 分 =====\n")

# 模拟答案：前20题故意答错几个，后20题全对（仅为演示）
simulated_answers = []
for i, (english, chinese, word_type) in enumerate(questions):
    if i % 5 == 0:  # 每5题错1题，故意写错
        simulated_answers.append("wrong_answer")
    else:
        simulated_answers.append(english)

for i, (english, chinese, word_type) in enumerate(questions, 1):
    print(f"第 {i}/{total} 题")
    print(f"中文释义：{chinese}")
    if word_type:
        print(f"词性提示：{word_type}")

    answer = simulated_answers[i-1]
    print(f"请输入英文单词：{answer}")

    if answer.lower() == english.lower():
        print("回答正确！\n")
        correct += 1
    else:
        print(f"回答错误！正确答案是：{english}\n")
        wrong.append((english, chinese, word_type, answer))

score = round(correct * points_per_question, 1)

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
