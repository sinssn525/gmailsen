import os
import random
import re
import sys
import threading
import time
import tkinter as tk
from datetime import timedelta
from tkinter import filedialog, messagebox, ttk

from utils.contacts import load_contacts
from utils.gmail_client import MAX_ATTACHMENT_SIZE, send_with_backoff
from utils.template import load_template, render_template

FONT = ("Microsoft YaHei", 11)
FONT_SMALL = ("Microsoft YaHei", 10)


class EmailSenderGUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Gmail 批量邮件发送器 (SMTP)")
        self.root.geometry("700x600")
        self.root.resizable(False, False)

        self.contacts = []
        self.template_text = ""
        self.sender_email = ""
        self.app_password = ""
        self.attachments: list[str] = []
        self._pause_event = threading.Event()
        self._pause_event.set()
        self._send_thread: threading.Thread | None = None
        self._stop_flag = False

        self._build_config_page()

    def _clear_frame(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def _build_config_page(self):
        self._clear_frame()

        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="配置发送任务", font=("Microsoft YaHei", 14, "bold")).grid(
            row=0, column=0, columnspan=3, pady=(0, 15), sticky=tk.W
        )

        # Sender email
        ttk.Label(frame, text="发件人邮箱:", font=FONT).grid(row=1, column=0, sticky=tk.W, pady=5)
        self.entry_sender = ttk.Entry(frame, width=45, font=FONT_SMALL)
        self.entry_sender.grid(row=1, column=1, padx=5, columnspan=2, sticky=tk.W)

        # App password
        ttk.Label(frame, text="App Password:", font=FONT).grid(row=2, column=0, sticky=tk.W, pady=5)
        self.entry_password = ttk.Entry(frame, width=45, font=FONT_SMALL, show="*")
        self.entry_password.grid(row=2, column=1, padx=5, columnspan=2, sticky=tk.W)

        # Excel
        ttk.Label(frame, text="联系人 Excel:", font=FONT).grid(row=3, column=0, sticky=tk.W, pady=5)
        self.entry_excel = ttk.Entry(frame, width=45, font=FONT_SMALL)
        self.entry_excel.grid(row=3, column=1, padx=5)
        ttk.Button(frame, text="选择", command=self._pick_excel).grid(row=3, column=2)

        # Word
        ttk.Label(frame, text="邮件模板 Word:", font=FONT).grid(row=4, column=0, sticky=tk.W, pady=5)
        self.entry_template = ttk.Entry(frame, width=45, font=FONT_SMALL)
        self.entry_template.grid(row=4, column=1, padx=5)
        ttk.Button(frame, text="选择", command=self._pick_template).grid(row=4, column=2)

        # Subject
        ttk.Label(frame, text="邮件主题:", font=FONT).grid(row=5, column=0, sticky=tk.W, pady=5)
        self.entry_subject = ttk.Entry(frame, width=45, font=FONT_SMALL)
        self.entry_subject.grid(row=5, column=1, padx=5, columnspan=2, sticky=tk.W)

        # Attachments
        ttk.Label(frame, text="附件:", font=FONT).grid(row=6, column=0, sticky=tk.W, pady=5)
        attach_frame = ttk.Frame(frame)
        attach_frame.grid(row=6, column=1, columnspan=2, sticky=tk.W)
        ttk.Button(attach_frame, text="添加", command=self._add_attachment).pack(side=tk.LEFT)
        ttk.Button(attach_frame, text="移除", command=self._remove_attachment).pack(side=tk.LEFT, padx=5)
        self.list_attachments = tk.Listbox(frame, width=50, height=3, font=FONT_SMALL)
        self.list_attachments.grid(row=7, column=1, columnspan=2, sticky=tk.W, pady=5)

        # Limits
        limit_frame = ttk.Frame(frame)
        limit_frame.grid(row=8, column=0, columnspan=3, sticky=tk.W, pady=10)
        ttk.Label(limit_frame, text="每日上限:", font=FONT).pack(side=tk.LEFT)
        self.spin_limit = ttk.Spinbox(limit_frame, from_=1, to=2000, width=8, font=FONT_SMALL)
        self.spin_limit.set(500)
        self.spin_limit.pack(side=tk.LEFT, padx=5)
        ttk.Label(limit_frame, text="最小间隔(秒):", font=FONT).pack(side=tk.LEFT, padx=(15, 0))
        self.spin_min = ttk.Spinbox(limit_frame, from_=10, to=300, width=8, font=FONT_SMALL)
        self.spin_min.set(60)
        self.spin_min.pack(side=tk.LEFT, padx=5)
        ttk.Label(limit_frame, text="最大间隔(秒):", font=FONT).pack(side=tk.LEFT, padx=(15, 0))
        self.spin_max = ttk.Spinbox(limit_frame, from_=10, to=300, width=8, font=FONT_SMALL)
        self.spin_max.set(90)
        self.spin_max.pack(side=tk.LEFT, padx=5)

        ttk.Button(frame, text="下一步：预览", command=self._go_preview).grid(
            row=9, column=0, columnspan=3, pady=25
        )

        # Warmup notice
        ttk.Label(
            frame,
            text="⚠️ 新账户建议首周每天不超过 10-20 封，逐步提升以降低被封风险。",
            font=FONT_SMALL,
            foreground="red",
        ).grid(row=10, column=0, columnspan=3, sticky=tk.W)

    def _pick_excel(self):
        path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx")])
        if path:
            self.entry_excel.delete(0, tk.END)
            self.entry_excel.insert(0, path)

    def _pick_template(self):
        path = filedialog.askopenfilename(filetypes=[("Word files", "*.docx")])
        if path:
            self.entry_template.delete(0, tk.END)
            self.entry_template.insert(0, path)

    def _add_attachment(self):
        if len(self.attachments) >= 3:
            messagebox.showwarning("附件限制", "最多只能添加 3 个附件")
            return
        path = filedialog.askopenfilename()
        if not path:
            return
        size = os.path.getsize(path)
        if size > MAX_ATTACHMENT_SIZE:
            messagebox.showerror(
                "附件过大",
                f"文件超过 25MB 限制:\n{path}\n大小: {size / (1024 * 1024):.1f} MB",
            )
            return
        self.attachments.append(path)
        self.list_attachments.insert(tk.END, path)

    def _remove_attachment(self):
        selection = self.list_attachments.curselection()
        if selection:
            idx = selection[0]
            self.list_attachments.delete(idx)
            del self.attachments[idx]

    def _go_preview(self):
        sender_email = self.entry_sender.get().strip()
        app_password = self.entry_password.get().strip()
        excel_path = self.entry_excel.get().strip()
        template_path = self.entry_template.get().strip()
        subject = self.entry_subject.get().strip()

        if not sender_email or not app_password:
            messagebox.showerror("输入错误", "请填写发件人邮箱和 App Password")
            return
        if not excel_path or not template_path or not subject:
            messagebox.showerror("输入错误", "请填写所有必填项")
            return

        try:
            self.contacts = load_contacts(excel_path)
        except Exception as e:
            messagebox.showerror("读取失败", f"读取联系人失败:\n{e}")
            return

        if not self.contacts:
            messagebox.showwarning("无联系人", "Excel 中未找到有效联系人")
            return

        try:
            self.template_text = load_template(template_path)
        except Exception as e:
            messagebox.showerror("读取失败", f"读取模板失败:\n{e}")
            return

        if not self.template_text.strip():
            messagebox.showwarning(
                "模板为空",
                "未从模板文件中读取到任何文本内容。\n"
                "请检查文件是否正确，或尝试将内容放在普通段落中。",
            )
            return

        min_interval = int(self.spin_min.get())
        max_interval = int(self.spin_max.get())
        if min_interval > max_interval:
            messagebox.showerror("参数错误", "最小间隔不能大于最大间隔")
            return

        limit = int(self.spin_limit.get())
        if len(self.contacts) > limit:
            self.contacts = self.contacts[:limit]
            messagebox.showinfo(
                "数量截断", f"联系人超过每日上限，已截断至前 {limit} 条"
            )

        # Check for unknown placeholders
        placeholders = set(re.findall(r"%[A-Z]+%", self.template_text))
        supported = {"%NAME%", "%COMPANY%", "%COUNTRY%"}
        unknown = placeholders - supported
        if unknown:
            messagebox.showwarning(
                "占位符提示",
                f"模板中发现不支持的占位符: {', '.join(unknown)}\n"
                f"目前仅支持: %NAME%, %COMPANY%, %COUNTRY%",
            )

        self.sender_email = sender_email
        self.app_password = app_password
        self.subject = subject
        self._min_interval = min_interval
        self._max_interval = max_interval
        self._build_preview_page()

    def _build_preview_page(self):
        self._clear_frame()

        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="邮件预览", font=("Microsoft YaHei", 14, "bold")).pack(
            anchor=tk.W, pady=(0, 10)
        )

        preview_body = render_template(self.template_text, self.contacts[0])
        info = f"发件人: {self.sender_email}\n"
        info += f"收件人: {self.contacts[0]['email']}\n姓名: {self.contacts[0]['name']}\n\n"
        if self.attachments:
            info += f"附件: {', '.join(self.attachments)}\n\n"
        info += f"主题: {self.subject}\n{'-'*40}\n{preview_body}"

        text_frame = ttk.Frame(frame)
        text_frame.pack(fill=tk.BOTH, expand=True)

        text = tk.Text(text_frame, wrap=tk.WORD, font=FONT_SMALL, height=18)
        scrollbar = ttk.Scrollbar(text_frame, command=text.yview)
        text.config(yscrollcommand=scrollbar.set)

        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        text.insert(tk.END, info)
        text.config(state=tk.DISABLED)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=10)
        ttk.Button(btn_frame, text="返回修改", command=self._build_config_page).pack(
            side=tk.LEFT, padx=5
        )
        ttk.Button(btn_frame, text="开始发送", command=self._go_send).pack(
            side=tk.RIGHT, padx=5
        )

    def _go_send(self):
        self._build_send_page()
        self._stop_flag = False
        self._pause_event.set()
        self._send_thread = threading.Thread(target=self._send_worker, daemon=True)
        self._send_thread.start()

    def _build_send_page(self):
        self._clear_frame()

        frame = ttk.Frame(self.root, padding=20)
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="发送进度", font=("Microsoft YaHei", 14, "bold")).pack(
            anchor=tk.W, pady=(0, 10)
        )

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            frame, variable=self.progress_var, maximum=len(self.contacts), length=600
        )
        self.progress_bar.pack(fill=tk.X, pady=5)

        self.label_stats = ttk.Label(frame, text="准备发送...", font=FONT)
        self.label_stats.pack(anchor=tk.W, pady=5)

        self.text_log = tk.Text(frame, wrap=tk.WORD, font=("Consolas", 9), height=15)
        self.text_log.pack(fill=tk.BOTH, expand=True)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=10)
        self.btn_pause = ttk.Button(btn_frame, text="暂停", command=self._toggle_pause)
        self.btn_pause.pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="中止", command=self._stop_send).pack(
            side=tk.LEFT, padx=5
        )

    def _log(self, msg: str):
        """线程安全的日志输出。"""
        self.root.after(0, lambda: self._do_log(msg))

    def _do_log(self, msg: str):
        self.text_log.insert(tk.END, msg + "\n")
        self.text_log.see(tk.END)

    def _update_progress(self, value: int):
        self.root.after(0, lambda: self.progress_var.set(value))

    def _update_stats(self, text: str):
        self.root.after(0, lambda: self.label_stats.config(text=text))

    def _set_pause_btn_state(self, state: str):
        self.root.after(0, lambda: self.btn_pause.config(state=state))

    def _toggle_pause(self):
        if self._pause_event.is_set():
            self._pause_event.clear()
            self.btn_pause.config(text="继续")
            self._log("[暂停] 用户暂停发送")
        else:
            self._pause_event.set()
            self.btn_pause.config(text="暂停")
            self._log("[继续] 恢复发送")

    def _stop_send(self):
        self._stop_flag = True
        self._pause_event.set()
        self._log("[中止] 用户请求中止发送")

    def _send_worker(self):
        total = len(self.contacts)
        success_count = 0
        fail_count = 0
        start_time = time.time()
        min_interval = self._min_interval
        max_interval = self._max_interval
        subject = self.subject
        attachments = self.attachments or None

        for idx, contact in enumerate(self.contacts, start=1):
            if self._stop_flag:
                break

            self._pause_event.wait()
            if self._stop_flag:
                break

            body = render_template(self.template_text, contact)
            result = send_with_backoff(
                sender_email=self.sender_email,
                app_password=self.app_password,
                to=contact["email"],
                subject=subject,
                body=body,
                attachments=attachments,
            )

            if result["success"]:
                success_count += 1
                self._log(f"[{idx}/{total}] ✓ {contact['email']} ({contact['name']})")
            else:
                fail_count += 1
                self._log(
                    f"[{idx}/{total}] ✗ {contact['email']} ({contact['name']}) - {result['error']}"
                )

            self._update_progress(idx)
            elapsed = int(time.time() - start_time)
            self._update_stats(
                f"已发: {idx}/{total} | 成功: {success_count} | 失败: {fail_count} | 用时: {timedelta(seconds=elapsed)}"
            )

            if idx < total and not self._stop_flag:
                sleep_seconds = random.uniform(min_interval, max_interval)
                self._log(f"    等待 {sleep_seconds:.1f} 秒...")
                slept = 0.0
                while slept < sleep_seconds:
                    if self._stop_flag:
                        break
                    self._pause_event.wait()
                    if self._stop_flag:
                        break
                    step = min(0.5, sleep_seconds - slept)
                    time.sleep(step)
                    slept += step

        total_elapsed = int(time.time() - start_time)
        self._log("=" * 40)
        self._log("发送结束")
        self._log(f"总计: {total} | 成功: {success_count} | 失败: {fail_count}")
        self._log(f"用时: {timedelta(seconds=total_elapsed)}")
        self._update_stats(
            f"完成 | 成功: {success_count} | 失败: {fail_count} | 用时: {timedelta(seconds=total_elapsed)}"
        )
        self._set_pause_btn_state(tk.DISABLED)


def main():
    root = tk.Tk()
    app = EmailSenderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
