# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

这是一个英语词汇测试小工具，包含命令行（CLI）和图形界面（GUI）两个版本。核心逻辑是从 `words.xlsx` 读取单词列表，从中抽取题目并让用户根据中文释义写出对应的英文单词。

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 命令行测试
python vocab_test.py

# 图形界面测试
python vocab_test_gui.py

# 生成示例词表（覆盖 words.xlsx）
python generate_words.py

# 演示脚本（模拟答题，输出到终端）
python demo_test.py
```

## 架构

### 数据源

- `words.xlsx`：Excel 词表，三列：`英文单词`、`中文释义`、`词性`。第一行为表头，数据从第二行开始。`generate_words.py` 内嵌了一个 111 词的示例列表，截取前 100 条写入该文件。

### 核心模块

| 文件 | 说明 |
|------|------|
| `vocab_test.py` | CLI 入口。`load_words()` 读取 Excel；`select_questions()` 按"后半部分为新词、前半部分为旧词"的策略抽取 40 题（默认 20 新+20 旧）并打乱；`run_test()` / `show_results()` 处理终端交互与计分。 |
| `vocab_test_gui.py` | tkinter GUI 入口。复用 `load_words()` 和 `select_questions()` 的逻辑，界面分为：加载页 → 答题页 → 结果页（含错题回顾滚动列表）。 |
| `demo_test.py` | 演示脚本，导入 `vocab_test` 的函数，通过硬编码答案模拟答题流程。 |
| `generate_words.py` | 生成初始 `words.xlsx`，内置示例单词列表。 |

### 抽题策略

`select_questions(words, total=40, new_count=20)`：
1. 单词总数 ≤ `total` 时全部抽取并打乱。
2. 否则以中间索引切分：后半段视为"新词"，前半段视为"旧词"。
3. 尽量按 `new_count` / `total - new_count` 的比例抽取，若某一方不足则优先从另一方补足到 `total`。

### 环境注意事项

- 多个脚本顶部包含 Windows 绝对路径的 `sys.path.insert`，指向本机 Python 的 site-packages 目录。修改或跨平台运行时需注意。
- GUI 版本使用 `tkinter`，在标准 Python 发行版中通常自带，但在某些 Linux 环境中可能需要单独安装。
