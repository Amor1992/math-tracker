#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
演示脚本 - 模拟处理作业照片
"""

import sys
import io
from pathlib import Path

# Windows UTF-8 设置
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 设置路径
sys.path.insert(0, str(Path(__file__).parent))

from homework_processor import process_from_ai_analysis
from dashboard_generator import update_all_dashboards
from lesson_generator import LessonGenerator

def demo():
    """演示完整流程"""
    print("=" * 60)
    print("       Math Tracker Demo - Homework Processing")
    print("=" * 60)
    
    # 模拟AI分析结果 - 大宝的作业
    print("\n[1] Simulating AI analysis of homework photo...")
    print("    Child: Dabao (Grade 2)")
    print("    Source: Math Workbook Page 15")
    
    ai_analysis = {
        "problems": [
            {
                "content": "小明有5个苹果，小红有3个苹果，一共有多少个苹果？",
                "child_answer": "7",
                "correct_answer": "8",
                "is_correct": False,
                "problem_type": "应用题",
                "keywords": ["一共", "总数"]
            },
            {
                "content": "12 + 8 = ?",
                "child_answer": "20",
                "correct_answer": "20",
                "is_correct": True,
                "problem_type": "计算题",
                "keywords": ["加法"]
            },
            {
                "content": "停车场有15辆车，开走了7辆，还剩多少辆？",
                "child_answer": "9",
                "correct_answer": "8",
                "is_correct": False,
                "problem_type": "应用题",
                "keywords": ["还剩", "减法"]
            },
            {
                "content": "35 - 18 = ?",
                "child_answer": "17",
                "correct_answer": "17",
                "is_correct": True,
                "problem_type": "计算题",
                "keywords": ["减法"]
            },
            {
                "content": "小红有6支铅笔，小明比小红多4支，小明有多少支？",
                "child_answer": "9",
                "correct_answer": "10",
                "is_correct": False,
                "problem_type": "应用题",
                "keywords": ["比...多", "求相差"]
            }
        ]
    }
    
    print(f"    Problems detected: {len(ai_analysis['problems'])}")
    
    # 处理作业
    print("\n[2] Processing homework...")
    result = process_from_ai_analysis(
        photo_path="demo_photo.jpg",
        child_id=1,  # 大宝
        ai_analysis=ai_analysis,
        homework_date="2026-04-07",
        source="数学练习册第15页"
    )
    
    print(f"\n[3] Results:")
    print(f"    Batch ID: {result['batch_id']}")
    print(f"    Total: {result['total']} problems")
    print(f"    Correct: {result['correct']}")
    print(f"    Wrong: {result['wrong']}")
    
    # 生成额外演示讲解
    print("\n[4] Generating demo lesson...")
    generator = LessonGenerator()
    
    demo_problem = {
        'id': 999,
        'content': '小明有5个苹果，小红有3个苹果，一共有多少个？',
        'problem_type': '应用题'
    }
    
    demo_kp = {
        'name': '求总数问题',
        'code': '2W-001',
        'drawing_methods': ['线段图', '韦恩图']
    }
    
    lesson_path = generator.generate_lesson(demo_problem, demo_kp)
    print(f"    Demo lesson: {lesson_path}")
    
    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60)
    print(f"""
Output files:
  - Dashboard: D:\\edu\\math-tracker\\output\\dashboard\\dashboard_all.html
  - Dashboard (Dabao): D:\\edu\\math-tracker\\output\\dashboard\\dashboard_child_1.html
  - Lessons: D:\\edu\\math-tracker\\output\\lessons\\

Open the dashboard in browser to see the results!
""")
    
    return result

if __name__ == "__main__":
    demo()
