#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
一键初始化脚本
"""

import sys
import os
import io
from pathlib import Path

# 强制设置标准输出为UTF-8
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 添加当前目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from math_tracker import init_db, get_children, get_all_knowledge_points, get_wrong_stats
from dashboard_generator import update_all_dashboards

def main():
    print("=" * 50)
    print("[*] Math Tracker System - Initializing...")
    print("=" * 50)
    
    # 1. 初始化数据库
    print("\n[1] Initializing database...")
    init_db()
    
    # 2. 验证初始数据
    print("\n[2] Verifying seed data...")
    children = get_children()
    print(f"   [OK] Children count: {len(children)}")
    for c in children:
        print(f"        - {c['name']} (Grade {c['grade']})")
    
    kps = get_all_knowledge_points()
    print(f"   [OK] Knowledge points: {len(kps)}")
    
    # 3. 生成初始看板
    print("\n[3] Generating dashboards...")
    update_all_dashboards()
    
    # 4. 显示系统状态
    print("\n[4] System status...")
    stats = get_wrong_stats()
    print(f"   Wrong answers: {stats['total']}")
    
    print("\n" + "=" * 50)
    print("[OK] Initialization complete!")
    print("=" * 50)
    
    print("""
Usage:
1. View dashboard: output/dashboard/dashboard_all.html
2. Process homework via AI assistant
3. Lessons saved to: output/lessons/

Database: data/math_tracker.db
""")

if __name__ == "__main__":
    main()
