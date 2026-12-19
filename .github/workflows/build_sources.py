#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
自动测活采集站，生成 LibreTV 可订阅的 sources.json
放在仓库根目录，由 GitHub Actions 定时执行
"""

import json
import re
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed

# ========== 在这里维护你的候选域名 ==========
CANDIDATES = [
    "https://www.hongniuzy2.com",
    "http://api.apibdzy.com",
    "https://api.ukuapi.com",
    "http://api.fqzy.cc",
    "http://www.kuaibozy.com",
    "http://zy.yilans.net:8090",
    "https://cj.ffzyapi.com",
    "https://heimuer.tv",
    "https://tyyszy.com",
    "https://caiji.qhzyapi.com",
    "http://haiwaikan.com",
    "http://ys9.cttv.vip",
]

# 需要特殊路径的站点
SPECIAL_API = {
    "http://www.kuaibozy.com": "/api.php/provide/vod/from/kbm3u8/",
    "https://api.ukuapi.com": "/api.php/provide/vod/",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json, text/plain, */*",
}

TIMEOUT = 15
# ==========================================


def api_path(url):
    """返回该站点的完整接口地址"""
    base = url.rstrip("/")
    if base in SPECIAL_API:
        return base + SPECIAL_API[base]
    return base + "/api.php/provide/vod/"


def check(url):
    """测活：返回 (url, ok, msg)"""
    api = api_path(url)
    try:
        req = urllib.request.Request(api, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(2048).decode("utf-8", "ignore")
            if "list" in body or "vod_name" in body or "class" in body:
                return url, True, "200+valid"
            return url, False, "200 but unexpected body"
    except urllib.error.HTTPError as e:
        return url, False, f"HTTP {e.code}"
    except urllib.error.URLError as e:
        return url, False, f"URLError {e.reason}"
    except Exception as e:
        return url, False, str(e)[:60]


def name_of(url):
    return re.sub(r"^https?://", "", url).split("/")[0]


def main():
    alive = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {pool.submit(check, u): u for u in CANDIDATES}
        for fut in as_completed(futures):
            url, ok, msg = fut.result()
            flag = "OK  " if ok else "FAIL"
            print(f"{flag} {url}  ({msg})")
            if ok:
                alive.append(url)

    # 生成 sources.json
    sources = []
    for url in alive:
        n = name_of(url)
        sources.append({
            "key": n,
            "name": n,
            "api": api_path(url),
            "detail": "",
            "playUrl": "",
            "type": 1,
            "searchable": True,
            "quickSearch": True,
        })

    with open("sources.json", "w", encoding="utf-8") as f:
        json.dump(sources, f, ensure_ascii=False, indent=2)

    # 生成空的 live.m3u，避免 Actions 提交时报文件不存在
    with open("live.m3u", "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")

    print(f"\n共 {len(alive)}/{len(CANDIDATES)} 个源可用，已写入 sources.json")


if __name__ == "__main__":
    main()
