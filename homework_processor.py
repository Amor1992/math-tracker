#!/usr/bin/env python3
"""
作业处理主流程
接收作业照片 → 识别题目 → 判断对错 → 录入数据库 → 生成讲解 → 更新看板
"""

import os
import json
import re
from pathlib import Path
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).parent.absolute()
PHOTOS_DIR = BASE_DIR / "data" / "photos"

# 导入核心模块
from math_tracker import (
    init_db, get_children, get_child, create_batch, update_batch_stats,
    find_knowledge_point, add_wrong_answer, update_wrong_lesson_path,
    get_wrong_answers, get_wrong_stats
)
from lesson_generator import LessonGenerator, generate_lesson_for_wrong_answer
from dashboard_generator import update_all_dashboards

# 确保目录存在
PHOTOS_DIR.mkdir(parents=True, exist_ok=True)


class HomeworkProcessor:
    """作业处理器"""
    
    def __init__(self):
        self.lesson_generator = LessonGenerator()
    
    def process_photo(self, photo_path: str, child_id: int,
                      homework_date: str = None, source: str = None) -> Dict:
        """
        处理作业照片的主流程
        
        Args:
            photo_path: 照片路径
            child_id: 孩子ID
            homework_date: 作业日期
            source: 来源描述
        
        Returns:
            处理结果字典
        """
        print(f"\n📝 开始处理作业照片...")
        print(f"   孩子: {get_child(child_id)['name']}")
        print(f"   照片: {photo_path}")
        
        # 1. 创建作业批次
        batch_id = create_batch(
            child_id=child_id,
            photo_path=photo_path,
            photo_date=homework_date,
            source=source
        )
        print(f"   ✅ 创建批次: #{batch_id}")
        
        # 2. 分析照片（这里需要调用AI视觉能力）
        # 在实际使用时，这个方法会返回识别结果
        analysis_result = self._analyze_photo_placeholder(photo_path)
        
        # 3. 处理每道题目
        problems = analysis_result.get('problems', [])
        wrong_items = []
        
        for i, problem in enumerate(problems, 1):
            print(f"\n   📌 处理第 {i} 题...")
            
            # 判断对错
            is_correct = problem.get('is_correct', True)
            
            if not is_correct:
                # 错题处理
                wrong_item = self._process_wrong_problem(
                    problem, child_id, batch_id
                )
                wrong_items.append(wrong_item)
                print(f"      ❌ 错题已记录: ID={wrong_item['wrong_id']}")
            else:
                print(f"      ✅ 正确")
        
        # 4. 更新批次统计
        total = len(problems)
        wrong_count = len(wrong_items)
        correct_count = total - wrong_count
        update_batch_stats(batch_id, total, correct_count, wrong_count)
        
        print(f"\n   📊 批次统计: 共{total}题, 正确{correct_count}题, 错误{wrong_count}题")
        
        # 5. 为每道错题生成讲解
        for item in wrong_items:
            self._generate_and_save_lesson(item)
        
        # 6. 更新看板
        update_all_dashboards()
        print(f"   📈 看板已更新")
        
        return {
            'batch_id': batch_id,
            'total': total,
            'correct': correct_count,
            'wrong': wrong_count,
            'wrong_items': wrong_items
        }
    
    def _analyze_photo_placeholder(self, photo_path: str) -> Dict:
        """
        照片分析占位符
        
        ⚠️ 实际使用时，这个方法应该：
        1. 读取图片
        2. 调用AI视觉模型识别题目内容
        3. 判断答案对错
        4. 返回结构化数据
        
        返回格式：
        {
            "problems": [
                {
                    "content": "题目内容",
                    "child_answer": "孩子的答案",
                    "correct_answer": "正确答案",
                    "is_correct": false,
                    "problem_type": "应用题",
                    "keywords": ["加法", "总数"]
                },
                ...
            ]
        }
        """
        # 这里返回示例数据
        # 实际使用时应该抛出异常提示需要AI分析
        return {
            "problems": [],
            "note": "⚠️ 此方法需要被AI分析功能覆盖"
        }
    
    def _process_wrong_problem(self, problem: Dict, child_id: int,
                               batch_id: int) -> Dict:
        """处理单道错题"""
        content = problem.get('content', '')
        child_answer = problem.get('child_answer', '')
        correct_answer = problem.get('correct_answer', '')
        keywords = problem.get('keywords', [])
        problem_type = problem.get('problem_type', '应用题')
        
        # 匹配知识点
        kp = find_knowledge_point(keywords, problem_type)
        kp_id = kp['id'] if kp else None
        
        # 分析错误类型
        error_type = self._analyze_error_type(child_answer, correct_answer)
        
        # 录入错题
        wrong_id = add_wrong_answer(
            child_id=child_id,
            problem_content=content,
            child_answer=child_answer,
            correct_answer=correct_answer,
            batch_id=batch_id,
            knowledge_point_id=kp_id,
            error_type=error_type
        )
        
        return {
            'wrong_id': wrong_id,
            'content': content,
            'child_answer': child_answer,
            'correct_answer': correct_answer,
            'knowledge_point': kp,
            'error_type': error_type
        }
    
    def _analyze_error_type(self, child_answer: str, 
                           correct_answer: str) -> str:
        """分析错误类型"""
        try:
            child_num = float(child_answer)
            correct_num = float(correct_answer)
            
            # 简单的错误类型判断
            diff = abs(child_num - correct_num)
            
            if diff == 1 or diff == 10:
                return '粗心'
            elif child_num == correct_num * 10 or child_num == correct_num / 10:
                return '计算错误'
            else:
                return '理解错误'
        except:
            return '其他错误'
    
    def _generate_and_save_lesson(self, wrong_item: Dict) -> str:
        """为错题生成讲解页面"""
        wrong_id = wrong_item['wrong_id']
        
        # 获取完整的错题信息
        wrong_answers = get_wrong_answers()
        wrong_info = next((w for w in wrong_answers if w['id'] == wrong_id), None)
        
        if not wrong_info:
            print(f"      ⚠️ 未找到错题记录: {wrong_id}")
            return None
        
        # 生成讲解
        problem = {
            'id': wrong_info.get('problem_id'),
            'content': wrong_info.get('problem_content', ''),
            'problem_type': '应用题'
        }
        
        knowledge_point = None
        if wrong_info.get('kp_code'):
            knowledge_point = {
                'name': wrong_info.get('kp_name'),
                'code': wrong_info.get('kp_code'),
                'drawing_methods': ['线段图']
            }
        
        lesson_path = self.lesson_generator.generate_lesson(problem, knowledge_point)
        
        # 更新数据库
        update_wrong_lesson_path(wrong_id, lesson_path)
        
        print(f"      📚 讲解已生成: {lesson_path}")
        
        return lesson_path


def analyze_homework_photo_with_ai(photo_path: str) -> Dict:
    """
    使用AI分析作业照片（供外部调用）
    
    这个函数应该由外部AI来调用实现。
    
    期望返回格式：
    {
        "problems": [
            {
                "content": "完整的题目内容，包括题目描述和孩子的答案",
                "child_answer": "孩子写下的答案（仅数字或答案部分）",
                "correct_answer": "正确的答案",
                "is_correct": false,
                "problem_type": "应用题/计算题/填空题/选择题",
                "keywords": ["关键词1", "关键词2"]
            }
        ]
    }
    
    关键词示例：
    - "一共"、"总共" → 求总数问题
    - "还剩"、"剩下" → 求剩余问题
    - "比...多"、"比...少" → 求相差问题
    - "倍" → 倍数问题
    - "平均" → 平均分问题
    """
    pass


def process_from_ai_analysis(photo_path: str, child_id: int,
                            ai_analysis: Dict,
                            homework_date: str = None,
                            source: str = None) -> Dict:
    """
    从AI分析结果处理作业
    
    这是主要的入口函数，当AI完成照片分析后调用此函数。
    
    Args:
        photo_path: 照片路径
        child_id: 孩子ID（1=大宝，2=二宝）
        ai_analysis: AI分析结果，格式见 analyze_homework_photo_with_ai 的文档
        homework_date: 作业日期（YYYY-MM-DD格式）
        source: 来源描述（如"数学练习册第10页"）
    
    Returns:
        处理结果，包含batch_id、统计数据、错题列表等
    """
    processor = HomeworkProcessor()
    
    # 替换占位符方法
    processor._analyze_photo_placeholder = lambda path: ai_analysis
    
    return processor.process_photo(photo_path, child_id, homework_date, source)


# ========== 便捷命令 ==========

def quick_process(photo_path: str, child_name: str, 
                  problems: List[Dict], source: str = None) -> Dict:
    """
    快速处理接口（用于命令行调用）
    
    Args:
        photo_path: 照片路径
        child_name: 孩子名字（"大宝"或"二宝"）
        problems: 题目列表
        source: 来源
    
    Returns:
        处理结果
    """
    # 获取孩子ID
    children = get_children()
    child_map = {c['name']: c['id'] for c in children}
    child_id = child_map.get(child_name)
    
    if not child_id:
        raise ValueError(f"未找到孩子: {child_name}。可用: {list(child_map.keys())}")
    
    ai_analysis = {"problems": problems}
    
    return process_from_ai_analysis(
        photo_path=photo_path,
        child_id=child_id,
        ai_analysis=ai_analysis,
        source=source
    )


if __name__ == "__main__":
    # 初始化数据库
    init_db()
    
    # 显示帮助信息
    print("""
📚 小学数学错题追踪系统

使用方法：

1. 通过AI分析照片后调用：
   from homework_processor import process_from_ai_analysis
   
   result = process_from_ai_analysis(
       photo_path="作业照片.jpg",
       child_id=1,  # 1=大宝，2=二宝
       ai_analysis={
           "problems": [
               {
                   "content": "小明有5个苹果，小红有3个苹果，一共有多少个？",
                   "child_answer": "7",
                   "correct_answer": "8",
                   "is_correct": False,
                   "problem_type": "应用题",
                   "keywords": ["一共", "总数"]
               }
           ]
       },
       source="数学练习册第10页"
   )

2. 查看系统状态：
   - 看板: output/dashboard/dashboard_all.html
   - 讲解: output/lessons/
   - 数据库: data/math_tracker.db
""")
