#!/usr/bin/env python3
"""One bounded maintenance entrypoint for Paper Trans.

Acquisition keeps its own schedule.  This coordinator owns all recurring
post-processing, PDF retry, cache cleanup, restart, and weekly host cleanup so
cron does not encode workflow logic in a dozen independent lines.
"""

import argparse
import datetime as dt
import os
import subprocess
import sys
import uuid


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = os.environ.get("PAPER_TRANS_PYTHON") or os.environ.get(
    "SERVER_PYTHON", sys.executable
)

REPAIR_HEARTBEAT_MESSAGE = """每4小时 PDF 修复 heartbeat。继续本线程用户授权的近三个月修复批次，
使用 /root/.codex/skills/paper-trans-repair/SKILL.md。先读取 snapshot 和现有队列日志；
队列运行时不重复启动、不杀进程，检查进展并按证据归因修复共享机制；队列结束且仍有
可修复残留时，通过 workspace-ctl 继续有界修复，保留有效翻译缓存。禁止更换未授权模型、
降低质量门禁、删除受保护 PDF 或改动其他项目。额度/鉴权/源码缺失等阻断应明确汇报，
不要无效重复请求。固定本线程原始修复范围，不能因为论文滑出滚动窗口而宣告完成。
仅在本批次所有 PDF 与关联索引通过质量和可访问性验收后，执行
workspace-ctl paper cron-install --stop-heartbeat 并报告完成；否则保留 heartbeat。
只报告有意义的进展、残留数量和阻断原因。"""


def heartbeat_command(thread):
    return [os.path.expanduser("~/.local/bin/codex"), "queue", "--thread",
            str(uuid.UUID(str(thread))), "--message", REPAIR_HEARTBEAT_MESSAGE, "--resume"]


def maintenance_commands(now=None, include_host_cleanup=True):
    now = now or dt.datetime.now()
    commands = [
        [PYTHON, os.path.join(ROOT, "scripts", "cleanup_orphan_artifacts.py"),
         "--pdf-retention", "--grace-days", "0", "--apply", "--json"],
        [os.path.join(ROOT, "scripts", "cleanup_docker_cache.sh")],
        [os.path.join(ROOT, "scripts", "restart_translation_container.sh")],
        [PYTHON, os.path.join(ROOT, "run_repair.py"), "--post", "--days", "2"],
        [
            PYTHON,
            os.path.join(ROOT, "run_repair.py"),
            "--retry-pdf",
            "--days",
            "7",
        ],
    ]
    if now.day == 28:
        commands.extend(
            [
                [
                    PYTHON,
                    os.path.join(ROOT, "run_repair.py"),
                    "--post",
                    "--mode",
                    "monthly",
                    "--days",
                    "60",
                ],
                [
                    PYTHON,
                    os.path.join(ROOT, "run_repair.py"),
                    "--retry-pdf",
                    "--mode",
                    "monthly",
                    "--days",
                    "60",
                ],
            ]
        )
    if include_host_cleanup and now.weekday() == 6:
        commands.append([os.path.join(ROOT, "scripts", "weekly_cleanup.sh")])
    return commands


def main():
    parser = argparse.ArgumentParser(description="Run the bounded maintenance cycle")
    parser.add_argument(
        "--no-host-cleanup",
        action="store_true",
        help="skip the Sunday host cleanup step",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--heartbeat-thread", type=uuid.UUID,
                        help="wake the existing repair thread; do not run daily maintenance")
    parser.add_argument("--pdf-retention-only", action="store_true",
                        help="只执行 PDF 保留策略；与 --dry-run 合用时实际预览候选文件")
    args = parser.parse_args()

    if args.heartbeat_thread:
        command = heartbeat_command(args.heartbeat_thread)
        if args.dry_run:
            print(command)
            return 0
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=120)
        print(f"[heartbeat] {dt.datetime.now().isoformat(timespec='seconds')}", flush=True)
        print(result.stdout, end="", flush=True)
        print(result.stderr, end="", file=sys.stderr, flush=True)
        # Codex queue may exit zero when enqueue succeeds but resume fails.
        return result.returncode or (1 if "warning" in result.stderr.lower() else 0)

    failures = []
    commands = maintenance_commands(
        include_host_cleanup=not args.no_host_cleanup
    )
    if args.pdf_retention_only:
        command = commands[0]
        if args.dry_run:
            command.remove("--apply")
        return subprocess.run(command, cwd=ROOT).returncode
    for command in commands:
        print("[maintenance] " + " ".join(command), flush=True)
        if args.dry_run:
            continue
        result = subprocess.run(command, cwd=ROOT)
        if result.returncode:
            failures.append((result.returncode, command))
            print(
                "[maintenance] WARN: step failed; continuing independent steps",
                flush=True,
            )

    if failures:
        print(
            "[maintenance] failed steps: "
            + "; ".join(
                "exit={} {}".format(code, " ".join(command))
                for code, command in failures
            ),
            flush=True,
        )
        return 1
    print("[maintenance] complete", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
