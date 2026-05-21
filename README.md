# Ryan-CC

英语词汇测试相关的小工具（命令行与 GUI）。

## 环境

```bash
pip install -r requirements.txt
```

## 脚本

| 文件 | 说明 |
|------|------|
| `generate_words.py` | 生成词表 |
| `vocab_test.py` | 命令行测试 |
| `vocab_test_gui.py` | 图形界面测试 |
| `demo_test.py` | 演示/示例 |
| `email_sender.py` | Gmail 批量邮件发送（CLI） |
| `email_sender_gui.py` | Gmail 批量邮件发送（GUI） |

## 邮件发送器

### 前置准备

1. 在 [Google Cloud Console](https://console.cloud.google.com/) 创建项目并启用 **Gmail API**。
2. 进入 **Credentials** → 创建 **OAuth client ID**（类型选 Desktop app）。
3. 下载 JSON 文件并重命名为 `credentials.json`，放入项目根目录。
4. 安装依赖：`pip install -r requirements.txt`

### 准备文件

- **联系人 Excel**：第一行为表头，列顺序为 `姓名`、`邮箱`、`公司`、`国家`。从第二行开始为数据。
- **邮件模板 Word**：正文内使用 `%NAME%` 作为姓名占位符（可扩展 `%COMPANY%`、`%COUNTRY%`）。占位符请一次性完整输入，不要中途编辑或加粗，否则可能无法替换。
- **附件**（可选）：支持 1-3 个附件，单个不超过 25MB。

### CLI 用法

```bash
# 基础发送
python email_sender.py -c contacts.xlsx -t template.docx -s "邮件主题"

# 带附件
python email_sender.py -c contacts.xlsx -t template.docx -s "邮件主题" -a report.pdf img.jpg

# 调整速率和上限
python email_sender.py -c contacts.xlsx -t template.docx -s "邮件主题" --daily-limit 100 --min-interval 60 --max-interval 90
```

首次运行会弹出浏览器要求 OAuth2 授权，授权后生成 `token.json`，后续无需再次登录。

### GUI 用法

```bash
python email_sender_gui.py
```

三页式流程：配置页（选择文件和附件）→ 预览页（确认第一位联系人的邮件内容）→ 发送页（进度条、日志、暂停/继续/中止）。

### 安全提示

- `credentials.json` 和 `token.json` 已加入 `.gitignore`，**切勿提交到版本控制**。
- 免费 Gmail 每日限额约 500 封，但冷邮件建议每天不超过 30-50 封。新账户建议首周每天 10-20 封逐步预热。
- 每封邮件间隔 60-90 秒（可配置），降低被封风险。

## 仓库

- GitHub: [sinssn525/Ryan-CC](https://github.com/sinssn525/Ryan-CC)
