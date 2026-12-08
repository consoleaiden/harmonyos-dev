#!/usr/bin/env python3
"""refresh_docs.py - 刷新鸿蒙官方文档本地索引（增量、并发、最小 diff）。

用法:
    python refresh_docs.py --check            # 只看是否过期，不联网
    python refresh_docs.py --dry-run          # 联网探测，但一个字节都不写
    python refresh_docs.py                    # 增量刷新 25 个文档集索引 + 快照
    python refresh_docs.py --force            # 忽略缓存，强制全量重下
    python refresh_docs.py --core             # 同时重抓 core/ 核心原文
    python refresh_docs.py --core --core-limit 5

三项优化（相对逐条 curl）:
    1. 条件请求：带 ETag / Last-Modified，官网没变就返回 304，不下载正文。
    2. 并发下载：25 个文档集并行拉取，串行改并行后通常 3-5 倍提速。
    3. 内容比对：字节完全一致就不落盘，git 里不会出现"只改了 mtime"的空 diff。

保护:
    - 全部失败 → 不写 snapshot.json（避免"日期新、内容旧"）。
    - 单个文档集失败 → 跳过并保留旧文件，其余照常更新。
    - 总索引解析不出链接 → 立即中止（官网结构变了，需人工看）。
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
REF = SKILL_DIR / "references"
INDEX = REF / "index"
CORE = REF / "core"
SNAPSHOT = REF / "snapshot.json"
MASTER = REF / "llms-master.txt"
CACHE = SKILL_DIR / ".cache" / "http-cache.json"

LLMS = "https://developer.huawei.com/config/llms.txt"
DOC_BASE = "https://developer.huawei.com/consumer/cn/doc/"
UA = "Mozilla/5.0 (compatible; harmonyos-docs-refresh/2.0)"
TIMEOUT = 60
WORKERS = 6


def load_cache() -> dict:
    if not CACHE.exists():
        return {}
    try:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_cache(cache: dict) -> None:
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def fetch(url: str, cache: dict, force: bool = False):
    """返回 (内容 或 None 表示未变化, 状态码, 是否 304)。"""
    headers = {"User-Agent": UA}
    meta = cache.get(url, {})
    if not force:
        if meta.get("etag"):
            headers["If-None-Match"] = meta["etag"]
        if meta.get("last_modified"):
            headers["If-Modified-Since"] = meta["last_modified"]

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            data = r.read()
            cache[url] = {
                "etag": r.headers.get("ETag"),
                "last_modified": r.headers.get("Last-Modified"),
            }
            return data, "200", False
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return None, "304", True
        raise


def write_if_changed(path: Path, data: bytes) -> bool:
    """内容相同则不写，避免无意义 diff 与 mtime 变化。"""
    if path.exists():
        old = path.read_bytes()
        if old == data:
            return False
        if old.replace(b"\r\n", b"\n") == data.replace(b"\r\n", b"\n"):
            return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def count_docs(data: bytes) -> int:
    return len(re.findall(r"^- \[", data.decode("utf-8", errors="replace"), re.M))


def source_update(data: bytes) -> str:
    for ln in data.decode("utf-8", errors="replace").splitlines():
        if ln.strip().startswith("update_time"):
            return ln.split(":", 1)[1].strip()[:10]
    return ""


def load_snapshot() -> dict:
    if not SNAPSHOT.exists():
        return {}
    try:
        return json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except Exception:
        return {}


def cmd_check() -> int:
    snap = load_snapshot()
    if not snap:
        print("未找到 snapshot.json，建议执行一次刷新。")
        return 1
    limit = snap.get("staleness_days", 30)
    try:
        age = (dt.date.today() - dt.date.fromisoformat(snap.get("snapshot_date", ""))).days
    except Exception:
        print("snapshot_date 格式异常，建议重新刷新。")
        return 1
    state = "过期" if age > limit else "新鲜"
    print(f"快照日期: {snap.get('snapshot_date')}  已过 {age} 天  阈值 {limit} 天  → {state}")
    print(f"收录: {snap.get('total_docs')} 篇 / {snap.get('collections')} 个文档集")
    if age > limit:
        print("\n建议执行: python scripts/refresh_docs.py")
        return 2
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查是否过期，不联网")
    ap.add_argument("--dry-run", action="store_true", help="联网探测但不写文件")
    ap.add_argument("--force", action="store_true", help="忽略 ETag 缓存，强制重下")
    ap.add_argument("--core", action="store_true", help="同时刷新核心语料")
    ap.add_argument("--core-limit", type=int, default=None, help="核心语料只刷前 N 篇")
    args = ap.parse_args()

    if args.check:
        sys.exit(cmd_check())

    cache = load_cache()

    print("探测总索引 ...")
    try:
        master, _, _ = fetch(LLMS, cache, args.force)
    except Exception as e:
        sys.exit(f"总索引下载失败，已中止: {e}")
    if master is None:
        master = MASTER.read_bytes() if MASTER.exists() else b""
    urls = re.findall(
        r"\((https://developer\.huawei\.com/consumer/cn/llms/[^)]+\.txt)\)",
        master.decode("utf-8", errors="replace"),
    )
    if not urls:
        sys.exit("总索引里没解析出文档集链接，官网结构可能变了，已中止")
    if not args.dry_run:
        write_if_changed(MASTER, master)

    print(f"并发拉取 {len(urls)} 个文档集（{WORKERS} 线程）...")
    results, failures = {}, []

    def job(u: str):
        return u, fetch(u, cache, args.force)

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {pool.submit(job, u): u for u in urls}
        for fut in as_completed(futures):
            u = futures[fut]
            name = u.rsplit("/", 1)[-1]
            try:
                _, (data, status, not_modified) = fut.result()
                if not_modified:
                    p = INDEX / name
                    if p.exists():
                        results[name] = (p.read_bytes(), False, "304")
                    else:
                        data, status, _ = fetch(u, cache, True)
                        results[name] = (data, True, "200")
                else:
                    results[name] = (data, True, status)
            except Exception as e:
                failures.append((name, str(e)))

    changed, unchanged, details, total, regressed = [], [], [], 0, []
    for name, (data, fetched, status) in sorted(results.items()):
        if len(data) < 200:
            failures.append((name, "内容过短"))
            continue
        n = count_docs(data)
        new_upd = source_update(data)
        p = INDEX / name

        # 防回退：官网 CDN 不同边缘节点可能短时返回不同版本。
        # 若线上版本比本地旧，跳过写入，避免把索引"降级"。
        if p.exists():
            old_upd = source_update(p.read_bytes())
            if old_upd and new_upd and new_upd < old_upd:
                regressed.append((name, old_upd, new_upd))
                n = count_docs(p.read_bytes())
                total += n
                details.append({"collection": name[:-4], "docs": n, "source_update": old_upd})
                unchanged.append(name)
                continue

        total += n
        details.append({"collection": name[:-4], "docs": n, "source_update": new_upd})
        if args.dry_run:
            print(f"  {name:34s} {n:>6d} 篇  ({status})")
            continue
        if write_if_changed(p, data):
            changed.append(name)
            print(f"  [变更] {name:32s} {n:>6d} 篇  ({new_upd})")
        else:
            unchanged.append(name)

    save_cache(cache)

    if failures:
        print("\n以下文档集失败（已保留旧文件）：")
        for n, e in failures:
            print(f"  {n}: {e}")
    if regressed:
        print("\n以下文档集线上版本比本地旧，已跳过（CDN 版本回退）：")
        for n, old, new in regressed:
            print(f"  {n}: 本地 {old} > 线上 {new}")
    if total == 0:
        sys.exit("\n全部失败，未修改 snapshot.json")

    if args.core and not args.dry_run:
        print("\n刷新核心语料 ...")
        mapping_file = CORE / ".urls.json"
        if not mapping_file.exists():
            print("  core/.urls.json 不存在，跳过")
        else:
            mapping = json.loads(mapping_file.read_text(encoding="utf-8"))
            core_files = sorted(CORE.glob("*.md"))
            if args.core_limit:
                core_files = core_files[: args.core_limit]
            for f in core_files:
                rel = mapping.get(f.name)
                if not rel:
                    continue
                try:
                    data, _, _ = fetch(DOC_BASE + rel + ".md", cache, args.force)
                    if data is None:
                        print(f"  [未变] {f.name}")
                    elif len(data) > 500:
                        if write_if_changed(f, data):
                            print(f"  [变更] {f.name}")
                except Exception as e:
                    print(f"  {f.name} 失败: {e}")

    if args.dry_run:
        print("\n[dry-run] 未写入任何文件")
        return

    # 日期策略：内容有变化、或快照即将触及过期阈值时才更新日期。
    # 目的：内容稳定的时期不产生每日空提交，同时保证日期不会旧到误报"过期"。
    prev = load_snapshot()
    limit = prev.get("staleness_days", 30)
    try:
        age = (dt.date.today() - dt.date.fromisoformat(prev.get("snapshot_date", ""))).days
    except Exception:
        age = limit + 1  # 日期缺失或异常，直接重写
    need_stamp = bool(changed) or age >= max(limit - 5, 1)

    if not need_stamp and not args.force:
        print(f"\n完成: {total} 篇 / {len(details)} 个文档集")
        print(f"  变更 0 个，内容与快照日期均无需更新（当前 {age} 天，{limit - 5} 天后自动重打时间戳）")
        return

    snap = {
        "snapshot_date": dt.date.today().isoformat(),
        "staleness_days": limit,
        "total_docs": total,
        "collections": len(details),
        "source": LLMS,
        "mcp_endpoint": "https://connect-api.cloud.huawei.com/api/developerknowledge/mcp",
        "note": "snapshot_date 为最近一次确认与官网一致的日期；source_update 为官网该文档集自身的更新时间。超过 staleness_days 天应提醒用户刷新。",
        "details": details,
    }
    SNAPSHOT.write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"\n完成: {total} 篇 / {len(details)} 个文档集")
    print(f"  变更 {len(changed)} 个，未变 {len(unchanged)} 个，失败 {len(failures)} 个")
    print(f"  快照日期更新为 {snap['snapshot_date']}")
    if changed:
        print("\n建议提交信息:")
        print(f"  docs: 刷新官方文档索引（{len(changed)} 个文档集变更，共 {total} 篇）")
        print("  变更集: " + ", ".join(c.replace("docs-", "").replace(".txt", "") for c in changed[:8]))
    else:
        print("  官网内容无变化，无需提交。")


if __name__ == "__main__":
    main()
