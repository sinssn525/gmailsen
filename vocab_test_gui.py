import random
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, r"C:\Users\sinss\AppData\Local\Programs\Python\Python311\Lib\site-packages")

try:
    from openpyxl import load_workbook
except ImportError:
    messagebox.showerror("错误", "未安装 openpyxl。请运行：pip install openpyxl")
    sys.exit(1)


def load_words(excel_path: str):
    if not Path(excel_path).exists():
        raise FileNotFoundError(f"找不到文件：{excel_path}")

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


class VocabTestApp:
    def __init__(self, root):
        self.root = root
        self.root.title("单词测试")
        self.root.geometry("600x450")
        self.root.resizable(False, False)

        self.questions = []
        self.current_index = 0
        self.correct_count = 0
        self.wrong_answers = []
        self.total = 0
        self.points_per_question = 0

        self.build_start_screen()

    def build_start_screen(self):
        self.clear_window()

        frame = ttk.Frame(self.root, padding="30")
        frame.pack(expand=True, fill=tk.BOTH)

        ttk.Label(frame, text="单词测试", font=("Microsoft YaHei", 24, "bold")).pack(pady=(0, 20))

        file_frame = ttk.Frame(frame)
        file_frame.pack(fill=tk.X, pady=10)

        ttk.Label(file_frame, text="单词本：", font=("Microsoft YaHei", 11)).pack(side=tk.LEFT)
        self.file_var = tk.StringVar(value="words.xlsx")
        file_entry = ttk.Entry(file_frame, textvariable=self.file_var, font=("Microsoft YaHei", 10))
        file_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        ttk.Button(file_frame, text="浏览", command=self.browse_file).pack(side=tk.LEFT)

        self.info_label = ttk.Label(frame, text="", font=("Microsoft YaHei", 10), foreground="gray")
        self.info_label.pack(pady=10)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=20)

        ttk.Button(btn_frame, text="加载并查看", command=self.load_and_show).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="开始测试", command=self.start_test).pack(side=tk.LEFT, padx=5)

        self.load_and_show()

    def browse_file(self):
        path = filedialog.askopenfilename(filetypes=[("Excel 文件", "*.xlsx")])
        if path:
            self.file_var.set(path)
            self.load_and_show()

    def load_and_show(self):
        try:
            words = load_words(self.file_var.get())
            self.info_label.config(text=f"已加载 {len(words)} 个单词", foreground="green")
        except Exception as e:
            self.info_label.config(text=f"加载失败：{e}", foreground="red")

    def start_test(self):
        try:
            words = load_words(self.file_var.get())
        except Exception as e:
            messagebox.showerror("错误", str(e))
            return

        self.questions = select_questions(words)
        if not self.questions:
            messagebox.showwarning("提示", "单词数量不足，无法生成测试。")
            return

        self.current_index = 0
        self.correct_count = 0
        self.wrong_answers = []
        self.total = len(self.questions)
        self.points_per_question = 100 / self.total

        self.build_quiz_screen()
        self.show_question()

    def build_quiz_screen(self):
        self.clear_window()

        self.main_frame = ttk.Frame(self.root, padding="30")
        self.main_frame.pack(expand=True, fill=tk.BOTH)

        self.progress_label = ttk.Label(self.main_frame, text="", font=("Microsoft YaHei", 11), foreground="gray")
        self.progress_label.pack(anchor=tk.W, pady=(0, 10))

        self.chinese_label = ttk.Label(self.main_frame, text="", font=("Microsoft YaHei", 20, "bold"))
        self.chinese_label.pack(pady=10)

        self.type_label = ttk.Label(self.main_frame, text="", font=("Microsoft YaHei", 14), foreground="blue")
        self.type_label.pack(pady=5)

        self.answer_var = tk.StringVar()
        self.answer_entry = ttk.Entry(self.main_frame, textvariable=self.answer_var, font=("Microsoft YaHei", 14), justify="center")
        self.answer_entry.pack(pady=20, fill=tk.X)
        self.answer_entry.focus()
        self.answer_entry.bind("<Return>", lambda e: self.submit_answer())

        btn_frame = ttk.Frame(self.main_frame)
        btn_frame.pack(pady=10)

        self.submit_btn = ttk.Button(btn_frame, text="提交答案", command=self.submit_answer)
        self.submit_btn.pack(side=tk.LEFT, padx=5)

        self.feedback_label = ttk.Label(self.main_frame, text="", font=("Microsoft YaHei", 12))
        self.feedback_label.pack(pady=10)

    def show_question(self):
        if self.current_index >= self.total:
            self.show_results()
            return

        english, chinese, word_type = self.questions[self.current_index]
        self.progress_label.config(text=f"第 {self.current_index + 1} / {self.total} 题")
        self.chinese_label.config(text=chinese)
        self.type_label.config(text=f"词性：{word_type}" if word_type else "")
        self.answer_var.set("")
        self.feedback_label.config(text="")
        self.answer_entry.config(state="normal")
        self.submit_btn.config(state="normal")
        self.answer_entry.focus()

    def submit_answer(self):
        answer = self.answer_var.get().strip()
        english, chinese, word_type = self.questions[self.current_index]

        self.answer_entry.config(state="disabled")
        self.submit_btn.config(state="disabled")

        if answer.lower() == english.lower():
            self.correct_count += 1
            self.feedback_label.config(text="回答正确！", foreground="green")
        else:
            self.feedback_label.config(text=f"回答错误！正确答案是：{english}", foreground="red")
            self.wrong_answers.append((english, chinese, word_type, answer))

        self.current_index += 1
        self.root.after(1200, self.show_question)

    def show_results(self):
        self.clear_window()

        score = round(self.correct_count * self.points_per_question, 1)

        frame = ttk.Frame(self.root, padding="30")
        frame.pack(expand=True, fill=tk.BOTH)

        ttk.Label(frame, text="测试结果", font=("Microsoft YaHei", 22, "bold")).pack(pady=(0, 15))

        result_text = f"得分：{score} / 100\n正确：{self.correct_count} 题 / {self.total} 题\n正确率：{self.correct_count / self.total * 100:.1f}%"
        ttk.Label(frame, text=result_text, font=("Microsoft YaHei", 14)).pack(pady=10)

        if self.wrong_answers:
            ttk.Label(frame, text="错题回顾", font=("Microsoft YaHei", 14, "bold"), foreground="red").pack(pady=(15, 5))

            canvas = tk.Canvas(frame, height=180)
            scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
            scroll_frame = ttk.Frame(canvas)

            scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.create_window((0, 0), window=scroll_frame, anchor="nw", width=520)
            canvas.configure(yscrollcommand=scrollbar.set)

            for english, chinese, word_type, user_answer in self.wrong_answers:
                type_str = f"[{word_type}]" if word_type else ""
                text = f"{chinese} {type_str} => 正确答案：{english}，你的答案：{user_answer or '(空)'}"
                ttk.Label(scroll_frame, text=text, font=("Microsoft YaHei", 10), foreground="darkred").pack(anchor=tk.W, pady=2)

            canvas.pack(fill=tk.X, expand=True)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Button(frame, text="重新开始", command=self.build_start_screen).pack(pady=20)

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()


def main():
    root = tk.Tk()
    app = VocabTestApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
