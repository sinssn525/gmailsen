import argparse
import random
import sys
import time
from datetime import datetime, timedelta

from utils.contacts import load_contacts
from utils.gmail_client import send_with_backoff
from utils.template import load_template, render_template

DEFAULT_DAILY_LIMIT = 500
DEFAULT_MIN_INTERVAL = 60
DEFAULT_MAX_INTERVAL = 90


def parse_args():
    parser = argparse.ArgumentParser(description="Gmail 批量邮件发送工具 (SMTP)")
    parser.add_argument("--contacts", "-c", required=True, help="联系人 Excel 文件路径")
    parser.add_argument("--template", "-t", required=True, help="邮件模板 Word 文件路径")
    parser.add_argument("--subject", "-s", required=True, help="邮件主题")
    parser.add_argument("--sender", "-f", required=True, help="发件人 Gmail 邮箱")
    parser.add_argument("--password", "-p", required=True, help="Gmail App Password")
    parser.add_argument(
        "--attachments", "-a", nargs="*", default=[], help="附件路径（最多 3 个）"
    )
    parser.add_argument(
        "--daily-limit", "-l", type=int, default=DEFAULT_DAILY_LIMIT, help="每日发送上限"
    )
    parser.add_argument(
        "--min-interval", type=int, default=DEFAULT_MIN_INTERVAL, help="最小发送间隔（秒）"
    )
    parser.add_argument(
        "--max-interval", type=int, default=DEFAULT_MAX_INTERVAL, help="最大发送间隔（秒）"
    )
    parser.add_argument("--yes", "-y", action="store_true", help="跳过确认直接发送")
    return parser.parse_args()


def validate_args(args) -> list[str]:
    errors = []
    if args.daily_limit <= 0:
        errors.append("每日上限必须大于 0")
    if args.min_interval < 0 or args.max_interval < 0:
        errors.append("发送间隔不能为负数")
    if args.min_interval > args.max_interval:
        errors.append("最小间隔不能大于最大间隔")
    if len(args.attachments) > 3:
        errors.append("附件数量不能超过 3 个")
    return errors


def print_preview(contact: dict, body: str, subject: str, attachments: list[str], sender: str):
    print("\n" + "=" * 50)
    print("【邮件预览】（基于第一位联系人）")
    print("=" * 50)
    print(f"发件人: {sender}")
    print(f"收件人: {contact['email']}")
    print(f"主题:   {subject}")
    if attachments:
        print(f"附件:   {', '.join(attachments)}")
    print("-" * 50)
    print(body)
    print("=" * 50 + "\n")


def print_warmup_notice():
    print("⚠️  安全提示：")
    print("   若这是新 Gmail 账户或首次大量发送，建议前 1-2 周每天不超过 10-20 封，")
    print("   逐步提升发送量以降低被封禁风险。\n")


def format_eta(remaining_count: int, avg_interval: float) -> str:
    total_seconds = int(remaining_count * avg_interval)
    eta = datetime.now() + timedelta(seconds=total_seconds)
    return eta.strftime("%H:%M:%S")


def main():
    args = parse_args()
    errors = validate_args(args)
    if errors:
        for err in errors:
            print(f"错误: {err}", file=sys.stderr)
        sys.exit(1)

    try:
        contacts = load_contacts(args.contacts)
    except Exception as e:
        print(f"读取联系人失败: {e}", file=sys.stderr)
        sys.exit(1)

    if not contacts:
        print("未找到有效联系人，请检查 Excel 内容。", file=sys.stderr)
        sys.exit(1)

    if len(contacts) > args.daily_limit:
        print(
            f"警告: 联系人数量 ({len(contacts)}) 超过每日上限 ({args.daily_limit})，"
            f"将只发送前 {args.daily_limit} 封。"
        )
        contacts = contacts[: args.daily_limit]

    try:
        template_text = load_template(args.template)
    except Exception as e:
        print(f"读取模板失败: {e}", file=sys.stderr)
        sys.exit(1)

    preview_body = render_template(template_text, contacts[0])
    print_preview(contacts[0], preview_body, args.subject, args.attachments, args.sender)
    print_warmup_notice()

    if not args.yes:
        confirm = input(f"确认向 {len(contacts)} 位联系人发送邮件？请输入 yes: ")
        if confirm.strip().lower() != "yes":
            print("已取消发送。")
            sys.exit(0)

    success_count = 0
    fail_count = 0
    start_time = time.time()
    total = len(contacts)
    avg_interval = (args.min_interval + args.max_interval) / 2

    print(f"\n开始发送，共 {total} 封，预计完成时间: {format_eta(total, avg_interval)}\n")

    for idx, contact in enumerate(contacts, start=1):
        body = render_template(template_text, contact)
        result = send_with_backoff(
            sender_email=args.sender,
            app_password=args.password,
            to=contact["email"],
            subject=args.subject,
            body=body,
            attachments=args.attachments or None,
        )

        elapsed = time.time() - start_time
        progress = f"[{idx}/{total}]"

        if result["success"]:
            success_count += 1
            print(f"{progress} ✓ {contact['email']} ({contact['name']})")
        else:
            fail_count += 1
            print(
                f"{progress} ✗ {contact['email']} ({contact['name']}) - {result['error']}"
            )

        if idx < total:
            sleep_seconds = random.uniform(args.min_interval, args.max_interval)
            remaining = total - idx
            eta_str = format_eta(remaining, avg_interval)
            print(f"    等待 {sleep_seconds:.1f} 秒... 预计完成: {eta_str}")
            time.sleep(sleep_seconds)

    total_elapsed = time.time() - start_time
    print("\n" + "=" * 50)
    print("【发送完成】")
    print(f"总计: {total} 封")
    print(f"成功: {success_count}")
    print(f"失败: {fail_count}")
    print(f"用时: {timedelta(seconds=int(total_elapsed))}")
    print("=" * 50)


if __name__ == "__main__":
    main()
