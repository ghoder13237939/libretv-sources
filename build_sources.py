import requests
import json
import re
import time
from datetime import datetime

# ========== 基础配置 ==========
# 基础保底源（直接内置了扩充的高质量源，防止自动发现全挂了）
BASE_SOURCES = [
    # 经典稳定源
    "https://www.hongniuzy2.com",
    "http://api.apibdzy.com",
    "https://api.ukuapi.com",
    "http://api.fqzy.cc",
    "http://www.kuaibozy.com",
    "https://cj.ffzyapi.com",
    "https://heimuer.tv",
    "https://tyyszy.com",
    "https://caiji.qhzyapi.com",
    "http://haiwaikan.com",
    # 扩充的高质量源
    "http://cj.lziapi.com",
    "http://api.1080zyku.com",
    "https://zy.zcocc.com",
    "https://zy.kuluni.cn",
    "http://api.wlzhan.com",
    "https://zy.3487.top",
    "https://www.ruyicy.com",
    "https://api.wujinapi.me",
    "https://zy.aoxtv.com",
    "https://www.hanlanyun.vip",
    "http://ys9.cttv.vip",
    "http://zy.yilans.net:8090"
    "https://api.310tv.com",
    "https://cj.xn--zckx5a15a.com",
    "http://api.47api.com",
    "https://zy.zcocc.com",
    "https://api.wujinapi.me",
    "http://cj.lziapi.com",
    "https://zy.kuluni.cn",
    "http://api.wlzhan.com",
    "https://www.ruyicy.com",
    "https://zy.aoxtv.com"
]

# 自动发现的来源（去这些公开仓库里抓域名）
DISCOVERY_URLS = [
    "https://raw.githubusercontent.com/LibreSpark/LibreTV/main/src/config/api.json",
    "https://raw.githubusercontent.com/ly525/livestream_2025/main/api.json",
    "https://raw.githubusercontent.com/lllyasviel/Fooocus/main/maccms.txt",
]

# ========== 自动发现模块 ==========
def discover_sources():
    """从公开仓库自动抓取采集站域名"""
    discovered = set()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    for url in DISCOVERY_URLS:
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code == 200:
                text = resp.text
                # 用正则提取所有 http/https 开头的域名
                domains = re.findall(r'https?://[^\s"\'<>]+', text)
                for d in domains:
                    # 清理掉路径，只保留域名部分
                    clean = d.split('/api.php')[0].rstrip('/')
                    if 'api.php' in d or 'provide/vod' in d:
                        discovered.add(clean)
        except:
            continue

    return list(discovered)

# ========== 测活模块 ==========
def test_source(domain):
    """测试单个源是否可用（放宽判断：能返回正常 JSON 结构即可）"""
    api_url = f"{domain}/api.php/provide/vod/?ac=list"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

    try:
        start = time.time()
        resp = requests.get(api_url, headers=headers, timeout=8)
        elapsed = time.time() - start

        if resp.status_code == 200:
            data = resp.json()
            # 【关键修改】只要返回了 list 或 class 任意一个字段，就认为接口是活的
            if 'list' in data or 'class' in data:
                return {
                    "domain": domain,
                    "available": True,
                    "speed": round(elapsed, 2),
                    "count": len(data.get('list', []))
                }
    except:
        pass

    return {"domain": domain, "available": False, "speed": 0, "count": 0}

# ========== 主程序 ==========
def main():
    print(f"[{datetime.now()}] 开始自动发现源...")

    # 1. 自动发现新源
    discovered = discover_sources()
    print(f"自动发现 {len(discovered)} 个候选域名")

    # 2. 合并保底源和发现的源，去重
    all_candidates = list(set(BASE_SOURCES + discovered))
    print(f"合并后共 {len(all_candidates)} 个候选源，开始测活...")

    # 3. 逐个测活
    results = []
    for domain in all_candidates:
        print(f"  测试: {domain}")
        result = test_source(domain)
        results.append(result)
        if result['available']:
            print(f"    OK 可用 ({result['speed']}s, {result['count']}条)")
        else:
            print(f"    FAIL 不可用")

    # 4. 筛选可用源，按速度排序
    available = [r for r in results if r['available']]
    available.sort(key=lambda x: x['speed'])

    # 5. 生成 LibreTV 格式的 sources.json
    output = []
    for r in available:
        domain = r['domain']
        name = domain.replace('https://', '').replace('http://', '').split('/')[0]
        output.append({
            "key": name,
            "name": name,
            "api": f"{domain}/api.php/provide/vod/",
            "detail": "",
            "playUrl": "",
            "type": 1,
            "searchable": True,
            "quickSearch": True
        })

    # 6. 写入文件
    with open('sources.json', 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n完成！共 {len(output)} 个可用源已写入 sources.json")

if __name__ == '__main__':
    main()
