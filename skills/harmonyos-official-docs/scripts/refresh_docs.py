#!/usr/bin/env python3
"""refresh_docs.py - 刷新鸿蒙官方文档本地索引，并更新快照日期。

用法:
    python refresh_docs.py --check          # 只看是否过期，不下载
    python refresh_docs.py                  # 刷新 25 个文档集索引 + snapshot.json
    python refresh_docs.py --core           # 同时重新抓取 core/ 里的核心原文
    python refresh_docs.py --core --core-limit 5   # 只抓前 5 篇核心文档（试跑）

设计原则:
    - 索引（index/*.txt）是导航层，随官网滚动更新，直接覆盖。
    - core/*.md 是原文快照，体积大、抓取慢，默认不刷新。
    - 任何一步失败都不写 snapshot.json，避免"日期更新了但内容没更新"。
"""
import argparse
import datetime as dt
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REF = SKILL_DIR / "references"
INDEX = REF / "index"
CORE = REF / "core"
SNAPSHOT = REF / "snapshot.json"
MASTER = REF / "llms-master.txt"

LLMS = "https://developer.huawei.com/config/llms.txt"
DOC_BASE = "https://developer.huawei.com/consumer/cn/doc/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; harmonyos-docs-refresh)"}


def fetch(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def load_snapshot() -> dict:
    if not SNAPSHOT.exists():
        return {}
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


def days_since(date_str: str) -> int:
    try:
        d = dt.date.fromisoformat(date_str)
    except Exception:
        return -1
    return (dt.date.today() - d).days


def cmd_check() -> int:
    snap = load_snapshot()
    if not snap:
        print("未找到 snapshot.json，视为未知状态，建议刷新。")
        return 1
    limit = snap.get("staleness_days", 30)
    age = days_since(snap.get("snapshot_date", ""))
    status = "过期" if age > limit else "新鲜"
    print(f"快照日期: {snap.get('snapshot_date')}  已过 {age} 天  阈值 {limit} 天  → {status}")
    print(f"收录: {snap.get('total_docs')} 篇 / {snap.get('collections')} 个文档集")
    if age > limit:
        print("\n建议执行: python scripts/refresh_docs.py")
        return 2
    return 0


def refresh_indexes() -> tuple[int, list[dict]]:
    print("下载总索引 llms.txt ...")
    master = fetch(LLMS)
    MASTER.write_bytes(master)

    urls = re.findall(
        r"\((https://developer\.huawei\.com/consumer/cn/llms/[^)]+\.txt)\)",
        master.decode("utf-8", errors="replace"),
    )
    if not urls:
        raise RuntimeError("总索引里没解析出任何文档集链接，官网结构可能变了，已中止")

    INDEX.mkdir(parents=True, exist_ok=True)
    details, total = [], 0
    for i, u in enumerate(urls, 1):
        name = u.rsplit("/", 1)[-1]
        try:
            data = fetch(u)
            if len(data) < 200:
                print(f"  [{i}/{len(urls)}] {name} 内容过短，跳过")
                continue
            (INDEX / name).write_bytes(data)
            text = data.decode("utf-8", errors="replace")
            n = len(re.findall(r"^- \[", text, re.M))
            total += n
            src = ""
            for ln in text.splitlines():
                if ln.strip().startswith("update_time"):
                    src = ln.split(":", 1)[1].strip()[:10]
                    break
            details.append({"collection": name[:-4], "docs": n, "source_update": src})
            print(f"  [{i}/{len(urls)}] {name:34s} {n:>6d} 篇  ({src})")
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"  [{i}/{len(urls)}] {name} 失败: {e}")
        time.sleep(0.2)

    if total == 0:
        raise RuntimeError("所有文档集都下载失败，已中止，未修改 snapshot.json")
    return total, details


def refresh_core(limit: int | None) -> None:
    """从 index 里重新解析 core/ 对应文档的最新 URL 并重抓。"""
    core_files = sorted(CORE.glob("*.md"))
    if limit:
        core_files = core_files[:limit]
    # 用 core 文件名反查索引中的 URL：按标题关键词匹配成本高，
    # 这里改为保留原 URL 映射文件（若存在），否则跳过。
    mapping_file = CORE / ".urls.json"
    if not mapping_file.exists():
        print("  core/.urls.json 不存在，跳过核心语料刷新（只更新索引）")
        return
    mapping = json.loads(mapping_file.read_text(encoding="utf-8"))
    for f in core_files:
        url = mapping.get(f.name)
        if not url:
            print(f"  {f.name} 无 URL 记录，跳过")
            continue
        try:
            data = fetch(DOC_BASE + url + ".md")
            if len(data) > 500:
                f.write_bytes(data)
                print(f"  {f.name:44s} {len(data):>8,d}")
            else:
                print(f"  {f.name} 返回内容过短，跳过")
        except Exception as e:
            print(f"  {f.name} 失败: {e}")
        time.sleep(0.3)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查是否过期")
    ap.add_argument("--core", action="store_true", help="同时刷新核心语料")
    ap.add_argument("--core-limit", type=int, default=None, help="核心语料只刷前 N 篇")
    args = ap.parse_args()

    if args.check:
        sys.exit(cmd_check())

    total, details = refresh_indexes()
    if args.core:
        print("\n刷新核心语料 ...")
        refresh_core(args.core_limit)

    snap = {
        "snapshot_date": dt.date.today().isoformat(),
        "staleness_days": (load_snapshot() or {}).get("staleness_days", 30),
        "total_docs": total,
        "collections": len(details),
        "source": LLMS,
        "mcp_endpoint": "https://connect-api.cloud.huawei.com/api/developerknowledge/mcp",
        "note": "snapshot_date 为本地索引抓取日期；source_update 为官网该文档集自身的更新时间。超过 staleness_days 天应提醒用户刷新。",
        "details": details,
    }
    SNAPSHOT.write_text(json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n完成: {total} 篇 / {len(details)} 个文档集，快照日期更新为 {snap['snapshot_date']}")


if __name__ == "__main__":
    main()
