#!/usr/bin/env python3
# fireiptest.py -- 并发快速检测 FOFA 导出的 IP 列表
# 使用: python fireiptest.py ./your-fofa-list.csv
# 仅使用 Python 标准库

import sys
import csv
import socket
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

TCP_TIMEOUT = 3.0
OUTPUT_FILE = "Fire-Tested-Premium-IP-List.txt"
MAX_THREADS = 100  # 并发线程数量，可适当调整

def parse_csv(path):
    """读取 CSV，自动识别 ip / port / title 字段"""
    path = Path(path)
    if not path.exists():
        print("CSV 文件不存在:", path)
        sys.exit(2)

    with path.open(newline="", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            print("CSV 格式错误，缺少标题行。")
            sys.exit(1)
        headers = [h.lower() for h in reader.fieldnames]
        ip_key = next((h for h in headers if "ip" in h or "host" in h or "address" in h), None)
        port_key = next((h for h in headers if "port" in h), None)
        title_key = next((h for h in headers if "title" in h), None)
        entries = []
        for row in reader:
            ip = row.get(ip_key, "").strip() if ip_key else ""
            port = row.get(port_key, "").strip() if port_key else ""
            title = row.get(title_key, "").lower() if title_key else ""
            if not ip or not port:
                continue
            if "403" in title:  # title 里包含 403 Forbidden
                continue
            entries.append((ip, port))
        return entries

def is_tcp_open(ip, port, timeout=TCP_TIMEOUT):
    """检测 TCP 端口是否可连接"""
    try:
        with socket.create_connection((ip, int(port)), timeout=timeout):
            return True
    except Exception:
        return False

def test_entry(ip, port):
    """返回可用的 ip:port，否则返回 None"""
    return f"{ip}:{port}" if is_tcp_open(ip, port) else None

def main():
    if len(sys.argv) < 2:
        print("用法: python fireiptest.py ./your-fofa-list.csv")
        sys.exit(2)

    csv_path = sys.argv[1]
    entries = parse_csv(csv_path)
    if not entries:
        print("没有可检测的 IP 条目。")
        sys.exit(1)

    print(f"开始并发检测，共 {len(entries)} 个 IP...")

    ok_list = []
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        futures = {executor.submit(test_entry, ip, port): (ip, port) for ip, port in entries}
        for future in as_completed(futures):
            result = future.result()
            if result:
                print(result)
                ok_list.append(result)

    if ok_list:
        with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
            out.write("\n".join(ok_list))
        print(f"\n✅ 检测完成，共 {len(ok_list)} 个可用 IP。结果已保存到 {OUTPUT_FILE}")
    else:
        print("\n没有合适的IP, 不需要生成ip txt 文件。")

if __name__ == "__main__":
    main()
