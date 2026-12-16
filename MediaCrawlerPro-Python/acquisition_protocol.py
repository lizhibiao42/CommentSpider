"""Opt-in durable acquisition protocol for VoxAgent (legacy crawls are unchanged)."""
from __future__ import annotations

import asyncio
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

PROTOCOL_VERSION = "vox-acquisition-v1"
EVENT_PREFIX = "@@MCPRO_EVENT@@"
TABLES = {
    "bilibili_video": ("bili", "topic", "video_id"),
    "bilibili_video_comment": ("bili", "comment", "comment_id"),
    "xhs_note": ("xhs", "topic", "note_id"),
    "xhs_note_comment": ("xhs", "comment", "comment_id"),
    "douyin_aweme": ("dy", "topic", "aweme_id"),
    "douyin_aweme_comment": ("dy", "comment", "comment_id"),
    "reddit_post": ("reddit", "topic", "post_id"),
    "reddit_comment": ("reddit", "comment", "comment_id"),
}


def operation_id():
    value = os.getenv("VOX_ACQUISITION_ID", "")
    if value and not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", value):
        raise ValueError("Invalid acquisition ID")
    return value


def managed(table):
    return bool(operation_id()) and table in TABLES


def observation(table, row):
    from pkg.tools.user_privacy import (
        PERSISTED_ANALYSIS_FIELDS_BY_TABLE,
        sanitize_user_item,
    )
    platform, kind, key = TABLES[table]
    if not row.get(key):
        raise ValueError("Acquisition row is missing its platform identity")
    return (operation_id(), platform, kind, str(row[key]),
            json.dumps(
                sanitize_user_item(
                    dict(row),
                    preserve_fields=PERSISTED_ANALYSIS_FIELDS_BY_TABLE.get(table, ()),
                ),
                ensure_ascii=False,
                default=str,
            ))


def observation_sql(sqlite=False):
    columns = "operation_id,platform,kind,entity_id,payload"
    if sqlite:
        return (f"INSERT INTO vox_crawl_observation ({columns}) VALUES (?,?,?,?,?) "
                "ON CONFLICT(operation_id,kind,entity_id) DO UPDATE SET payload=excluded.payload")
    return (f"INSERT INTO vox_crawl_observation ({columns}) VALUES (%s,%s,%s,%s,%s) "
            "ON DUPLICATE KEY UPDATE payload=VALUES(payload)")


async def record_mysql(cur, table, item):
    key = TABLES[table][2]
    await cur.execute(f"SELECT * FROM `{table}` WHERE `{key}`=%s", (item[key],))
    row = await cur.fetchone()
    if not row:
        raise RuntimeError("Acquisition source write was not durable")
    await cur.execute(observation_sql(), observation(table, row))


async def record_sqlite(conn, table, item):
    key = TABLES[table][2]
    async with conn.execute(f"SELECT * FROM `{table}` WHERE `{key}`=?", (item[key],)) as cursor:
        row = await cursor.fetchone()
        if row is None:
            raise RuntimeError("Acquisition source write was not durable")
        value = dict(zip([c[0] for c in cursor.description], row))
    await conn.execute(observation_sql(True), observation(table, value))


def emit(status, **details):
    if operation_id():
        print(EVENT_PREFIX + json.dumps({"schema_version": PROTOCOL_VERSION,
              "operation_id": operation_id(), "status": status, **details}, ensure_ascii=False), flush=True)


async def initialize(database):
    if not operation_id():
        return
    from async_db import AsyncSQLiteDB
    sqlite = isinstance(database, AsyncSQLiteDB)
    await database.execute("""CREATE TABLE IF NOT EXISTS vox_crawl_observation (
        operation_id VARCHAR(100) NOT NULL, platform VARCHAR(16) NOT NULL,
        kind VARCHAR(16) NOT NULL, entity_id VARCHAR(128) NOT NULL, payload LONGTEXT NOT NULL,
        PRIMARY KEY (operation_id,kind,entity_id))""" + ("" if sqlite else " ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"))
    if not sqlite:
        platform = os.getenv("VOX_ACQUISITION_PLATFORM")
        tables = [table for table, spec in TABLES.items() if spec[0] == platform] + ["vox_crawl_observation"]
        for table in tables:
            rows = await database.query("SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s", table)
            if not rows or str(rows[0]["ENGINE"]).lower() != "innodb":
                raise ValueError("持久化采集要求源表使用 InnoDB，请准备兼容的采集存储")
    parent = os.getenv("VOX_CRAWLER_PARENT_PID", "")
    if parent.isdigit() and int(parent) > 0:
        threading.Thread(target=_watch_parent, args=(int(parent),),
                         daemon=True, name="acquisition-parent").start()


def _parent_is_alive(pid):
    if sys.platform == "win32":
        # os.kill(pid, 0) can terminate a Windows process. Query its handle instead.
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel32.WaitForSingleObject.restype = wintypes.DWORD
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not handle:
            # Access denied is not proof that the parent exited.
            return ctypes.get_last_error() != 87  # ERROR_INVALID_PARAMETER
        try:
            return kernel32.WaitForSingleObject(handle, 0) != 0  # WAIT_OBJECT_0
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _stop_crawler():
    if sys.platform == "win32":
        try:
            subprocess.run(["taskkill", "/PID", str(os.getpid()), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=5, check=False)
        except (OSError, subprocess.TimeoutExpired):
            pass
    elif os.getpgrp() == os.getpid():
        # Only kill an isolated crawler group, never the invoking shell's group.
        os.killpg(os.getpgrp(), signal.SIGKILL)
    os._exit(1)


def _watch_parent(pid):
    while _parent_is_alive(pid):
        time.sleep(1)
    _stop_crawler()


async def publish(database, status="running"):
    rows = await database.query(
        "SELECT kind,COUNT(*) n FROM vox_crawl_observation WHERE operation_id=%s GROUP BY kind", operation_id())
    counts = {r["kind"]: int(r["n"]) for r in rows}
    from repo.checkpoint import create_checkpoint_manager
    cp = await create_checkpoint_manager().load_checkpoint_by_id(operation_id())
    notes = cp.crawled_note_list if cp else []
    current = next((n.note_id for n in notes or [] if not n.is_success_crawled_comments), None)
    emit(status, platform=os.getenv("VOX_ACQUISITION_PLATFORM"),
         item_count=counts.get("topic", 0), comment_count=counts.get("comment", 0),
         current_object=current, checkpoint_id=operation_id(), checkpoint_created=bool(cp))


async def heartbeat(database):
    while True:
        try:
            await publish(database)
        except Exception:
            # Telemetry is optional; transaction/identity failures are not.
            pass
        await asyncio.sleep(1)
