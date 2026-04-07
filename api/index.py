#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Math Tracker Web API - Vercel Serverless Function
"""

import os
import sys
import json
import tempfile
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, send_file, render_template_string

# ========== 路径配置 ==========
VERCEL = os.environ.get("VERCEL") == "1"

if VERCEL:
    # Vercel 环境 - 使用 /tmp
    BASE_DIR = Path("/tmp/math-tracker")
    DATA_DIR = BASE_DIR / "data"
    OUTPUT_DIR = BASE_DIR / "output"
    DB_PATH = BASE_DIR / "data" / "math_tracker.db"
else:
    # 本地环境
    BASE_DIR = Path(__file__).parent.parent
    DATA_DIR = BASE_DIR / "data"
    OUTPUT_DIR = BASE_DIR / "output"
    DB_PATH = BASE_DIR / "data" / "math_tracker.db"

# 确保目录存在
for d in [DATA_DIR, OUTPUT_DIR, OUTPUT_DIR / "dashboard", OUTPUT_DIR / "lessons", DATA_DIR / "photos"]:
    d.mkdir(parents=True, exist_ok=True)

# 将父目录加入路径
sys.path.insert(0, str(BASE_DIR))

app = Flask(__name__)

# ========== 内联数据库模块 ==========
def get_db_connection():
    """获取数据库连接"""
    import sqlite3
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """初始化数据库"""
    if DB_PATH.exists():
        return
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 创建表
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS children (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            birth_year INTEGER DEFAULT 2018,
            grade INTEGER DEFAULT 2,
            avatar TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS knowledge_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            drawing_methods TEXT,
            keywords TEXT
        );
        
        CREATE TABLE IF NOT EXISTS wrong_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER,
            problem_content TEXT,
            child_answer TEXT,
            correct_answer TEXT,
            knowledge_point_id INTEGER,
            status TEXT DEFAULT 'new',
            lesson_path TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE TABLE IF NOT EXISTS homework_batches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            child_id INTEGER,
            total_problems INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            wrong_count INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        );
    """)
    
    # 插入初始数据
    cursor.executescript("""
        INSERT OR IGNORE INTO children (id, name, birth_year, grade, avatar) VALUES
        (1, '大宝', 2018, 2, '🦁'),
        (2, '二宝', 2018, 2, '🐰');
        
        INSERT OR IGNORE INTO knowledge_points (code, name, category, drawing_methods, keywords) VALUES
        ('2W-001', '求总数问题', '应用题', '["线段图"]', '一共,总数'),
        ('2W-002', '求剩余问题', '应用题', '["线段图"]', '还剩,剩下'),
        ('2W-003', '求相差问题', '应用题', '["线段图"]', '比...多,比...少'),
        ('2A-001', '加减法', '计算', '["数轴图"]', '加,减');
    """)
    
    conn.commit()
    conn.close()

def get_children():
    """获取所有孩子"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM children ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_stats():
    """获取统计"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM wrong_answers")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE status = 'new'")
    new_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE status = 'mastered'")
    mastered = cursor.fetchone()[0]
    
    conn.close()
    return {'total': total, 'new': new_count, 'mastered': mastered}

def add_wrong_answer(child_id, problem_content, child_answer, correct_answer):
    """添加错题"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO wrong_answers (child_id, problem_content, child_answer, correct_answer, status)
        VALUES (?, ?, ?, ?, 'new')
    """, (child_id, problem_content, child_answer, correct_answer))
    wrong_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return wrong_id

# 初始化数据库
try:
    init_database()
except Exception as e:
    print(f"Database init error: {e}")

# ========== HTML 模板 ==========
HTML_INDEX = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Math Tracker - 数学错题追踪</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>
.upload-zone { border: 3px dashed #cbd5e1; border-radius: 16px; padding: 40px; text-align: center; cursor: pointer; transition: all 0.3s; }
.upload-zone:hover { border-color: #667eea; background: #f0f4ff; }
.btn-primary { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px 24px; border-radius: 8px; border: none; cursor: pointer; font-weight: 600; }
.child-card { border-left: 4px solid #ddd; padding: 12px; margin: 8px 0; cursor: pointer; transition: all 0.2s; background: white; border-radius: 8px; }
.child-card:hover { border-left-color: #667eea; }
.child-card.selected { border-left-color: #27ae60; background: #f0fff0; }
</style>
</head>
<body class="bg-gray-100 min-h-screen p-4">
<div class="max-w-4xl mx-auto">
    <div class="text-center py-8">
        <h1 class="text-3xl font-bold text-gray-800">📚 Math Tracker</h1>
        <p class="text-gray-600">小学数学错题追踪系统</p>
        <p class="text-sm text-gray-500 mt-2">会画图就会解题</p>
    </div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <h2 class="text-lg font-semibold mb-4">选择孩子</h2>
        <div id="children-list" class="grid grid-cols-2 gap-4"></div>
        <input type="hidden" id="selected-child" value="">
    </div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <h2 class="text-lg font-semibold mb-4">上传作业</h2>
        <div class="upload-zone" id="upload-zone">
            <svg class="w-16 h-16 mx-auto mb-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
            </svg>
            <p class="text-gray-600" id="upload-text">点击或拖拽上传作业照片</p>
            <input type="file" id="photo-input" accept="image/*" style="display: none;">
        </div>
    </div>

    <div id="results" class="hidden">
        <div class="bg-white rounded-xl shadow-lg p-6">
            <h2 class="text-lg font-semibold mb-4">分析结果</h2>
            <div id="results-content"></div>
        </div>
    </div>

    <div class="text-center mt-8">
        <p class="text-gray-500 text-sm">演示版本 · 数据临时存储</p>
    </div>
</div>

<script>
let selectedChildId = null;

// 加载孩子列表
fetch('/api/children')
    .then(r => r.json())
    .then(children => {
        const list = document.getElementById('children-list');
        children.forEach(c => {
            const card = document.createElement('div');
            card.className = 'child-card';
            card.innerHTML = '<span class="text-xl mr-2">' + c.avatar + '</span><span class="font-medium">' + c.name + '</span>';
            card.onclick = () => selectChild(c.id, card);
            list.appendChild(card);
        });
    })
    .catch(err => console.error('Failed to load children:', err));

function selectChild(id, element) {
    document.querySelectorAll('.child-card').forEach(c => c.classList.remove('selected'));
    element.classList.add('selected');
    selectedChildId = id;
}

// 文件上传
const zone = document.getElementById('upload-zone');
zone.addEventListener('click', () => document.getElementById('photo-input').click());
zone.addEventListener('dragover', e => { e.preventDefault(); zone.style.borderColor = '#667eea'; });
zone.addEventListener('dragleave', () => zone.style.borderColor = '#cbd5e1');
zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.style.borderColor = '#cbd5e1';
    const file = e.dataTransfer.files[0];
    if (file && selectedChildId) uploadPhoto(file);
    else if (!selectedChildId) alert('请先选择孩子！');
});

document.getElementById('photo-input').addEventListener('change', e => {
    const file = e.target.files[0];
    if (file && selectedChildId) uploadPhoto(file);
    else if (!selectedChildId) alert('请先选择孩子！');
});

function uploadPhoto(file) {
    const formData = new FormData();
    formData.append('photo', file);
    formData.append('child_id', selectedChildId);

    document.getElementById('upload-text').textContent = '处理中...';

    fetch('/api/upload', { method: 'POST', body: formData })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showResults(data);
            } else {
                alert('错误: ' + data.error);
            }
            document.getElementById('upload-text').textContent = '点击或拖拽上传作业照片';
        })
        .catch(err => {
            alert('上传失败: ' + err.message);
            document.getElementById('upload-text').textContent = '点击或拖拽上传作业照片';
        });
}

function showResults(data) {
    const resultsDiv = document.getElementById('results');
    const content = document.getElementById('results-content');
    
    let html = '<div class="grid grid-cols-3 gap-4 mb-4">';
    html += '<div class="bg-gray-100 rounded-lg p-4 text-center"><div class="text-2xl font-bold">' + data.total + '</div><div class="text-sm text-gray-600">总题数</div></div>';
    html += '<div class="bg-green-100 rounded-lg p-4 text-center"><div class="text-2xl font-bold text-green-600">' + data.correct + '</div><div class="text-sm text-gray-600">正确</div></div>';
    html += '<div class="bg-red-100 rounded-lg p-4 text-center"><div class="text-2xl font-bold text-red-600">' + data.wrong + '</div><div class="text-sm text-gray-600">错误</div></div>';
    html += '</div>';
    
    content.innerHTML = html;
    resultsDiv.classList.remove('hidden');
}
</script>
</body>
</html>
"""

# ========== API 路由 ==========

@app.route("/")
def index():
    """主页"""
    return render_template_string(HTML_INDEX)

@app.route("/api/children")
def api_children():
    """获取孩子列表"""
    try:
        children = get_children()
        return jsonify([{"id": c["id"], "name": c["name"], "avatar": c["avatar"]} for c in children])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stats")
def api_stats():
    """获取统计"""
    try:
        stats = get_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/upload", methods=["POST"])
def api_upload():
    """处理上传"""
    try:
        photo = request.files.get("photo")
        child_id = request.form.get("child_id", type=int)
        
        if not child_id:
            return jsonify({"success": False, "error": "请选择孩子"}), 400
        
        # 模拟分析结果（演示用）
        # 实际部署需要接入 AI 视觉 API
        mock_problems = [
            {"content": "5 + 3 = ?", "child_answer": "7", "correct_answer": "8", "is_correct": False},
            {"content": "10 - 4 = ?", "child_answer": "6", "correct_answer": "6", "is_correct": True},
            {"content": "小明有5个苹果，小红有3个，一共有多少？", "child_answer": "7", "correct_answer": "8", "is_correct": False},
        ]
        
        # 记录错题
        wrong_items = []
        for p in mock_problems:
            if not p["is_correct"]:
                wrong_id = add_wrong_answer(
                    child_id, 
                    p["content"], 
                    p["child_answer"], 
                    p["correct_answer"]
                )
                wrong_items.append({"id": wrong_id, **p})
        
        total = len(mock_problems)
        correct = sum(1 for p in mock_problems if p["is_correct"])
        wrong = total - correct
        
        return jsonify({
            "success": True,
            "total": total,
            "correct": correct,
            "wrong": wrong,
            "wrong_items": wrong_items
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/health")
def health():
    """健康检查"""
    return jsonify({"status": "ok", "vercel": VERCEL})

# Vercel 入口
handler = app

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
