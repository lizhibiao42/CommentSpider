#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""同时启动抖音（dy）和小红书（xhs）两个爬虫进程。

设计说明：
  * 本脚本不修改 main.py，也不把两个平台塞进同一个进程；
  * 它同时启动两个 main.py 子进程，各自拥有独立的：
      - config.PLATFORM
      - 日志目录（logs/dy、logs/xhs）
      - 断点文件
      - 账号池客户端状态
  * 两个平台共用同一组 --keywords / --type / 数量上限等参数；
  * 两个子进程写入同一个 MySQL 库，但使用各自平台的表，不会冲突。

用法：
  uv run python dy_xhs_launch.py
  uv run python dy_xhs_launch.py --type search --keywords "家教,辅导,伴读"
  uv run python dy_xhs_launch.py --max_notes_count 40 --no-enable_comments
  uv run python dy_xhs_launch.py --dry-run
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent
MAIN_PY = PROJECT_ROOT / "main.py"

SUMMARY_RE = re.compile(r"---CRAWL_SUMMARY:\s*(\{.*\})---")


def log(message: str) -> None:
    print(f"[launcher] {message}", flush=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "同时启动抖音（dy）和小红书（xhs）两个爬虫进程。\n"
            "两个平台共用同一组关键词、抓取类型和数量参数。"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "示例：\n"
            "  uv run python dy_xhs_launch.py\n"
            "  uv run python dy_xhs_launch.py --type search --keywords \"家教,辅导,伴读\"\n"
            "  uv run python dy_xhs_launch.py --max_notes_count 40 --no-enable_comments\n"
            "  uv run python dy_xhs_launch.py --dry-run\n"
            "\n"
            "注意：\n"
            "  --platform、--urls、--checkpoint_id 是平台相关参数，不能在这里统一指定；\n"
            "  需要这些参数时，请分别运行 main.py。\n"
            "  默认使用 config/base_config.py 中的 KEYWORDS / CRAWLER_TYPE / 数量配置。"
        ),
    )

    parser.add_argument("--keywords", default=None,
                        help="两个平台共用的搜索关键词，逗号分隔；默认使用 base_config.py 的 KEYWORDS")
    parser.add_argument("--type", dest="crawler_type", default=None,
                        choices=["search", "detail", "creator", "homefeed", "hot_search"],
                        help="两个平台共用的抓取类型：search/detail/creator/homefeed/hot_search；"
                             "默认使用 base_config.py 的 CRAWLER_TYPE")
    parser.add_argument("--max_notes_count", type=int, default=None,
                        help="每个关键词最多抓取的帖子数量；默认使用 base_config.py")
    parser.add_argument("--max_comments_count", type=int, default=None,
                        help="每篇帖子最多抓取的一级评论数量；默认使用 base_config.py")
    parser.add_argument("--no-enable_comments", action="store_true",
                        help="关闭评论抓取")
    parser.add_argument("--enable_sub_comments", action="store_true",
                        help="开启二级评论抓取")
    checkpoint_group = parser.add_mutually_exclusive_group()
    checkpoint_group.add_argument("--enable_checkpoint", action="store_true",
                                  help="开启断点续爬")
    checkpoint_group.add_argument("--no-enable_checkpoint", action="store_true",
                                  help="关闭断点续爬")
    parser.add_argument("--stagger", type=float, default=0.0,
                        help="启动第二个平台的延迟秒数，默认 0（同时启动）；"
                             "如担心数据库迁移竞争可设为 2-3")
    parser.add_argument("--dry-run", action="store_true",
                        help="只打印两个平台将执行的命令，不启动爬虫")

    return parser


def build_common_args(args: argparse.Namespace) -> List[str]:
    common: List[str] = []
    if args.keywords is not None:
        common.extend(["--keywords", args.keywords])
    if args.crawler_type is not None:
        common.extend(["--type", args.crawler_type])
    if args.max_notes_count is not None:
        common.extend(["--max_notes_count", str(args.max_notes_count)])
    if args.max_comments_count is not None:
        common.extend(["--max_comments_count", str(args.max_comments_count)])
    if args.no_enable_comments:
        common.append("--no-enable_comments")
    if args.enable_sub_comments:
        common.append("--enable_sub_comments")
    if args.enable_checkpoint:
        common.append("--enable_checkpoint")
    if args.no_enable_checkpoint:
        common.append("--no-enable_checkpoint")
    common.extend(args.extra)
    return common


def reject_forbidden_args(parser: argparse.ArgumentParser, extra: List[str]) -> None:
    forbidden = ("--platform", "--urls", "--checkpoint_id")
    for arg in extra:
        for name in forbidden:
            if arg == name or arg.startswith(name + "="):
                parser.error(
                    f"{name} 是平台相关参数，不能由双平台启动器统一指定；"
                    "请分别运行 main.py。"
                )


def pump_output(
    platform: str,
    process: subprocess.Popen,
    summaries: Dict[str, dict],
) -> None:
    """把子进程输出逐行加平台前缀打印，并捕获 CRAWL_SUMMARY。"""
    if process.stdout is None:
        return
    for line in process.stdout:
        text = line.rstrip()
        print(f"[{platform}] {text}", flush=True)
        match = SUMMARY_RE.search(text)
        if match:
            try:
                summaries[platform] = json.loads(match.group(1))
            except json.JSONDecodeError:
                pass


def stop_processes(processes: Dict[str, subprocess.Popen]) -> None:
    for process in processes.values():
        if process.poll() is not None:
            continue
        try:
            if os.name == "nt":
                process.terminate()
            else:
                process.send_signal(signal.SIGINT)
        except OSError:
            try:
                process.terminate()
            except OSError:
                pass

    for platform, process in processes.items():
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            log(f"{platform} 未在 15 秒内退出，强制结束")
            try:
                process.kill()
                process.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                pass


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args, extra = parser.parse_known_args(argv)
    args.extra = extra
    reject_forbidden_args(parser, extra)

    if args.max_notes_count is not None and args.max_notes_count < 1:
        parser.error("--max_notes_count 必须 >= 1")
    if args.max_comments_count is not None and args.max_comments_count < 0:
        parser.error("--max_comments_count 必须 >= 0")
    if args.stagger < 0:
        parser.error("--stagger 必须 >= 0")

    if not MAIN_PY.is_file():
        log(f"找不到 {MAIN_PY}")
        return 1

    if os.getenv("VOX_ACQUISITION_ID"):
        log("检测到 VOX_ACQUISITION_ID：VoxAgent 托管采集模式一次只支持一个平台。")
        log("请分别运行两个 main.py，或不要设置 VOX_ACQUISITION_ID。")
        return 1

    python = sys.executable
    try:
        subprocess.run(
            [python, "-c", "import typer, aiomysql"],
            cwd=str(PROJECT_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except subprocess.CalledProcessError:
        log("当前 Python 环境缺少项目依赖（typer/aiomysql）。")
        log("请使用：uv run python dy_xhs_launch.py")
        return 1

    common_args = build_common_args(args)

    commands: Dict[str, List[str]] = {
        "xhs": [python, str(MAIN_PY), "--platform", "xhs", *common_args],
        "dy": [python, str(MAIN_PY), "--platform", "dy", *common_args],
    }

    if args.dry_run:
        log("DRY RUN：只打印命令，不启动爬虫。")
        for platform, command in commands.items():
            print(f"[{platform}] {shlex.join(command)}")
        return 0

    log(f"项目目录：{PROJECT_ROOT}")
    log(f"Python：{python}")
    log("两个平台将使用同一组参数：" + (" ".join(shlex.quote(item) for item in common_args) or "使用 base_config.py 默认值"))

    processes: Dict[str, subprocess.Popen] = {}
    summaries: Dict[str, dict] = {}
    threads: List[threading.Thread] = []

    child_env = os.environ.copy()
    child_env.setdefault("PYTHONUNBUFFERED", "1")

    try:
        for index, (platform, command) in enumerate(commands.items()):
            if index > 0 and args.stagger > 0:
                log(f"延迟 {args.stagger:g} 秒后启动 {platform} ...")
                time.sleep(args.stagger)

            log(f"启动 {platform}：{shlex.join(command)}")
            process = subprocess.Popen(
                command,
                cwd=str(PROJECT_ROOT),
                env=child_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            processes[platform] = process

            thread = threading.Thread(
                target=pump_output,
                args=(platform, process, summaries),
                daemon=True,
                name=f"output-{platform}",
            )
            thread.start()
            threads.append(thread)

        for platform, process in processes.items():
            code = process.wait()
            log(f"{platform} 进程退出，exit_code={code}")

    except KeyboardInterrupt:
        log("收到 Ctrl+C，正在停止两个平台 ...")
        stop_processes(processes)
        return 130
    except OSError as exc:
        log(f"启动子进程失败：{exc}")
        stop_processes(processes)
        return 1
    finally:
        for thread in threads:
            thread.join(timeout=3)

    exit_code = 0
    for platform in commands:
        process = processes.get(platform)
        summary = summaries.get(platform)
        if summary:
            status = summary.get("status", "unknown")
            message = f"{platform}: status={status}"
            if summary.get("error"):
                message += f", error={summary['error']}"
            log(message)
            if status != "completed":
                exit_code = 1
        else:
            code = process.returncode if process else "unknown"
            log(f"{platform}: 未捕获 CRAWL_SUMMARY，exit_code={code}")
            if process is None or process.returncode != 0:
                exit_code = 1

    return exit_code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\n已中断。", file=sys.stderr)
        raise SystemExit(130)
