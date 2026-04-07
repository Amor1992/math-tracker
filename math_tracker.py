#!/usr/bin/env python3
"""
小学数学错题追踪系统 - 核心模块
功能：数据库管理、作业处理、讲解生成
"""

import sqlite3
import json
import os
from datetime import datetime, date
from pathlib import Path
from typing import Optional, List, Dict, Any
import shutil

# 基础路径
BASE_DIR = Path(__file__).parent.absolute()
DB_PATH = BASE_DIR / "data" / "math_tracker.db"
OUTPUT_DIR = BASE_DIR / "output"
LESSONS_DIR = OUTPUT_DIR / "lessons"
DASHBOARD_DIR = OUTPUT_DIR / "dashboard"

# 确保目录存在
def ensure_dirs():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    LESSONS_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)

# 数据库连接
def get_db() -> sqlite3.Connection:
    ensure_dirs()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# 初始化数据库
def init_db():
    """初始化数据库结构和种子数据"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 读取并执行建表SQL
    schema_path = BASE_DIR / "SCHEMA.sql"
    if schema_path.exists():
        cursor.executescript(schema_path.read_text(encoding='utf-8'))
    
    # 读取并执行种子数据
    seed_path = BASE_DIR / "SEED_DATA.sql"
    if seed_path.exists():
        cursor.executescript(seed_path.read_text(encoding='utf-8'))
    
    conn.commit()
    conn.close()
    print(f"[OK] Database initialized: {DB_PATH}")

# ========== 孩子管理 ==========

def get_children() -> List[Dict]:
    """获取所有孩子列表"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM children ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_child(child_id: int) -> Optional[Dict]:
    """获取单个孩子信息"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM children WHERE id = ?", (child_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

# ========== 作业批次管理 ==========

def create_batch(child_id: int, photo_path: str = None, 
                 photo_date: str = None, source: str = None) -> int:
    """创建新的作业批次"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO homework_batches 
        (child_id, photo_path, photo_date, source)
        VALUES (?, ?, ?, ?)
    """, (child_id, photo_path, photo_date or date.today().isoformat(), source))
    batch_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return batch_id

def update_batch_stats(batch_id: int, total: int, correct: int, wrong: int):
    """更新批次统计"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE homework_batches 
        SET total_problems = ?, correct_count = ?, wrong_count = ?
        WHERE id = ?
    """, (total, correct, wrong, batch_id))
    conn.commit()
    conn.close()

# ========== 知识点管理 ==========

def find_knowledge_point(keywords: List[str], problem_type: str = None) -> Optional[Dict]:
    """根据关键词匹配知识点"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 构建模糊查询
    for kw in keywords:
        cursor.execute("""
            SELECT * FROM knowledge_points 
            WHERE keywords LIKE ? OR name LIKE ?
            LIMIT 1
        """, (f"%{kw}%", f"%{kw}%"))
        row = cursor.fetchone()
        if row:
            conn.close()
            return dict(row)
    
    conn.close()
    return None

def get_all_knowledge_points(grade: int = None) -> List[Dict]:
    """获取所有知识点"""
    conn = get_db()
    cursor = conn.cursor()
    if grade:
        cursor.execute("""
            SELECT * FROM knowledge_points 
            WHERE grade_level <= ? 
            ORDER BY category, grade_level
        """, (grade,))
    else:
        cursor.execute("SELECT * FROM knowledge_points ORDER BY category, grade_level")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# ========== 题目管理 ==========

def add_problem(content: str, knowledge_point_id: int = None,
                answer: str = None, problem_type: str = None,
                drawing_type: str = None, source: str = None) -> int:
    """添加新题目到题库"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO problems 
        (content, knowledge_point_id, answer, problem_type, drawing_type, source)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (content, knowledge_point_id, answer, problem_type, drawing_type, source))
    problem_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return problem_id

# ========== 错题记录管理 ==========

def add_wrong_answer(child_id: int, problem_content: str,
                     child_answer: str, correct_answer: str,
                     batch_id: int = None, problem_id: int = None,
                     knowledge_point_id: int = None,
                     error_type: str = None) -> int:
    """记录错题"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 如果没有题目ID，先创建题目
    if not problem_id:
        problem_id = add_problem(content=problem_content, 
                                 knowledge_point_id=knowledge_point_id)
    
    cursor.execute("""
        INSERT INTO wrong_answers 
        (child_id, problem_id, batch_id, child_answer, correct_answer,
         knowledge_point_id, error_type, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'new')
    """, (child_id, problem_id, batch_id, child_answer, correct_answer,
          knowledge_point_id, error_type))
    
    wrong_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return wrong_id

def update_wrong_lesson_path(wrong_id: int, lesson_path: str):
    """更新错题的讲解页面路径"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE wrong_answers SET lesson_path = ? WHERE id = ?
    """, (lesson_path, wrong_id))
    conn.commit()
    conn.close()

def get_wrong_answers(child_id: int = None, status: str = None,
                      limit: int = 50) -> List[Dict]:
    """获取错题列表"""
    conn = get_db()
    cursor = conn.cursor()
    
    sql = """
        SELECT w.*, p.content as problem_content, p.answer as correct_answer,
               k.name as kp_name, k.code as kp_code, c.name as child_name
        FROM wrong_answers w
        LEFT JOIN problems p ON w.problem_id = p.id
        LEFT JOIN knowledge_points k ON w.knowledge_point_id = k.id
        LEFT JOIN children c ON w.child_id = c.id
        WHERE 1=1
    """
    params = []
    
    if child_id:
        sql += " AND w.child_id = ?"
        params.append(child_id)
    if status:
        sql += " AND w.status = ?"
        params.append(status)
    
    sql += f" ORDER BY w.created_at DESC LIMIT {limit}"
    
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_wrong_stats(child_id: int = None) -> Dict:
    """获取错题统计"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 按状态统计
    if child_id:
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM wrong_answers
            WHERE child_id = ?
            GROUP BY status
        """, (child_id,))
    else:
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM wrong_answers
            GROUP BY status
        """)
    status_stats = {row['status']: row['count'] for row in cursor.fetchall()}
    
    # 按知识点统计
    if child_id:
        cursor.execute("""
            SELECT k.name, k.code, COUNT(*) as count
            FROM wrong_answers w
            LEFT JOIN knowledge_points k ON w.knowledge_point_id = k.id
            WHERE w.child_id = ?
            GROUP BY k.id
            ORDER BY count DESC
            LIMIT 10
        """, (child_id,))
    else:
        cursor.execute("""
            SELECT k.name, k.code, COUNT(*) as count
            FROM wrong_answers w
            LEFT JOIN knowledge_points k ON w.knowledge_point_id = k.id
            GROUP BY k.id
            ORDER BY count DESC
            LIMIT 10
        """)
    kp_stats = [dict(row) for row in cursor.fetchall()]
    
    # 按孩子统计
    cursor.execute("""
        SELECT c.name, c.avatar, COUNT(*) as count
        FROM wrong_answers w
        LEFT JOIN children c ON w.child_id = c.id
        GROUP BY w.child_id
    """)
    child_stats = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    
    return {
        'by_status': status_stats,
        'by_knowledge_point': kp_stats,
        'by_child': child_stats,
        'total': sum(status_stats.values())
    }

# ========== 复习记录 ==========

def add_review_log(wrong_id: int, result: str, 
                   child_response: str = None,
                   time_spent: int = None):
    """添加复习记录并更新状态"""
    conn = get_db()
    cursor = conn.cursor()
    
    # 添加记录
    cursor.execute("""
        INSERT INTO review_logs 
        (wrong_answer_id, result, child_response, time_spent_seconds)
        VALUES (?, ?, ?, ?)
    """, (wrong_id, result, child_response, time_spent))
    
    # 更新错题状态和分数
    cursor.execute("""
        UPDATE wrong_answers 
        SET review_count = review_count + 1,
            last_review_at = CURRENT_TIMESTAMP,
            mastery_score = CASE 
                WHEN ? = 'correct' THEN MIN(100, mastery_score + 20)
                WHEN ? = 'partial' THEN MIN(100, mastery_score + 10)
                ELSE MAX(0, mastery_score - 5)
            END,
            status = CASE
                WHEN mastery_score >= 80 THEN 'mastered'
                WHEN review_count >= 3 THEN 'learning'
                ELSE status
            END
        WHERE id = ?
    """, (result, result, wrong_id))
    
    conn.commit()
    conn.close()

# ========== 导出功能 ==========

def export_to_json() -> Dict:
    """导出所有数据为JSON（用于备份或分析）"""
    return {
        'children': get_children(),
        'wrong_answers': get_wrong_answers(limit=1000),
        'knowledge_points': get_all_knowledge_points(),
        'stats': get_wrong_stats(),
        'exported_at': datetime.now().isoformat()
    }

if __name__ == "__main__":
    # 初始化数据库
    init_db()
    
    # 测试
    print("\n[System Status]")
    stats = get_wrong_stats()
    print(f"  Children: {len(get_children())}")
    print(f"  Knowledge points: {len(get_all_knowledge_points())}")
    print(f"  Wrong answers: {stats['total']}")
