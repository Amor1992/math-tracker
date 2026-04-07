#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Math Tracker Web API - Vercel + Neon PostgreSQL
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, render_template_string
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

# ========== 数据库配置 ==========
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db_connection():
    """获取 PostgreSQL 连接"""
    if not DATABASE_URL:
        raise Exception('DATABASE_URL environment variable not set')
    
    conn = psycopg2.connect(DATABASE_URL)
    return conn

def init_database():
    """初始化数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 创建表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS children (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            birth_year INTEGER DEFAULT 2018,
            grade INTEGER DEFAULT 2,
            avatar TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_points (
            id SERIAL PRIMARY KEY,
            code TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            drawing_methods TEXT,
            keywords TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wrong_answers (
            id SERIAL PRIMARY KEY,
            child_id INTEGER REFERENCES children(id),
            problem_content TEXT,
            child_answer TEXT,
            correct_answer TEXT,
            knowledge_point_id INTEGER,
            status TEXT DEFAULT 'new',
            lesson_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS homework_batches (
            id SERIAL PRIMARY KEY,
            child_id INTEGER REFERENCES children(id),
            total_problems INTEGER DEFAULT 0,
            correct_count INTEGER DEFAULT 0,
            wrong_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 插入初始数据
    cursor.execute("""
        INSERT INTO children (id, name, birth_year, grade, avatar)
        VALUES (1, '大宝', 2018, 2, '🦁'), (2, '二宝', 2018, 2, '🐰')
        ON CONFLICT (id) DO NOTHING
    """)
    
    cursor.execute("""
        INSERT INTO knowledge_points (code, name, category, drawing_methods, keywords) VALUES
        ('2W-001', '求总数问题', '应用题', '["线段图"]', '一共,总数'),
        ('2W-002', '求剩余问题', '应用题', '["线段图"]', '还剩,剩下'),
        ('2W-003', '求相差问题', '应用题', '["线段图"]', '比...多,比...少'),
        ('2A-001', '加减法', '计算', '["数轴图"]', '加,减'),
        ('2A-002', '乘除法', '计算', '["方块图"]', '乘,除'),
        ('2G-001', '图形认识', '几何', '["示意图"]', '图形,形状'),
        ('2S-001', '统计', '统计', '["条形图"]', '统计,计数')
        ON CONFLICT (code) DO NOTHING
    """)
    
    conn.commit()
    conn.close()

def get_children():
    """获取所有孩子"""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute("SELECT * FROM children ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_stats(child_id=None):
    """获取统计"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if child_id:
        cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE child_id = %s", (child_id,))
    else:
        cursor.execute("SELECT COUNT(*) FROM wrong_answers")
    total = cursor.fetchone()[0]
    
    if child_id:
        cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE child_id = %s AND status = 'new'", (child_id,))
    else:
        cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE status = 'new'")
    new_count = cursor.fetchone()[0]
    
    if child_id:
        cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE child_id = %s AND status = 'mastered'", (child_id,))
    else:
        cursor.execute("SELECT COUNT(*) FROM wrong_answers WHERE status = 'mastered'")
    mastered = cursor.fetchone()[0]
    
    # 获取知识点分布
    cursor.execute("""
        SELECT kp.name, COUNT(*) as count
        FROM wrong_answers wa
        LEFT JOIN knowledge_points kp ON wa.knowledge_point_id = kp.id
        GROUP BY kp.name
        ORDER BY count DESC
        LIMIT 5
    """)
    by_topic = [{'name': row[0] or '未分类', 'count': row[1]} for row in cursor.fetchall()]
    
    conn.close()
    return {
        'total': total, 
        'new': new_count, 
        'mastered': mastered,
        'by_topic': by_topic
    }

def add_wrong_answer(child_id, problem_content, child_answer, correct_answer, knowledge_point_id=None):
    """添加错题"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO wrong_answers (child_id, problem_content, child_answer, correct_answer, knowledge_point_id, status)
        VALUES (%s, %s, %s, %s, %s, 'new')
        RETURNING id
    """, (child_id, problem_content, child_answer, correct_answer, knowledge_point_id))
    wrong_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return wrong_id

def get_wrong_answers(child_id=None, limit=50):
    """获取错题列表"""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    if child_id:
        cursor.execute("""
            SELECT wa.*, c.name as child_name, kp.name as kp_name
            FROM wrong_answers wa
            LEFT JOIN children c ON wa.child_id = c.id
            LEFT JOIN knowledge_points kp ON wa.knowledge_point_id = kp.id
            WHERE wa.child_id = %s
            ORDER BY wa.created_at DESC
            LIMIT %s
        """, (child_id, limit))
    else:
        cursor.execute("""
            SELECT wa.*, c.name as child_name, kp.name as kp_name
            FROM wrong_answers wa
            LEFT JOIN children c ON wa.child_id = c.id
            LEFT JOIN knowledge_points kp ON wa.knowledge_point_id = kp.id
            ORDER BY wa.created_at DESC
            LIMIT %s
        """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

# 初始化数据库
try:
    init_database()
except Exception as e:
    print(f"Database init warning: {e}")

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
.stat-card { background: white; border-radius: 12px; padding: 20px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.05); }
</style>
</head>
<body class="bg-gray-100 min-h-screen p-4">
<div class="max-w-4xl mx-auto">
    <div class="text-center py-8">
        <h1 class="text-3xl font-bold text-gray-800">📚 Math Tracker</h1>
        <p class="text-gray-600">小学数学错题追踪系统</p>
        <p class="text-sm text-gray-500 mt-2">会画图就会解题 · 数据云存储</p>
    </div>

    <div class="grid grid-cols-3 gap-4 mb-6" id="stats-overview"></div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <h2 class="text-lg font-semibold mb-4">选择孩子</h2>
        <div id="children-list" class="grid grid-cols-2 gap-4"></div>
        <input type="hidden" id="selected-child" value="">
    </div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <h2 class="text-lg font-semibold mb-4">上传作业照片</h2>
        <div class="upload-zone" id="upload-zone">
            <svg class="w-16 h-16 mx-auto mb-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
            </svg>
            <p class="text-gray-600" id="upload-text">点击或拖拽上传作业照片</p>
            <p class="text-sm text-gray-400 mt-2">AI 将自动识别题目并判断对错</p>
            <input type="file" id="photo-input" accept="image/*" style="display: none;">
        </div>
    </div>

    <div id="results" class="hidden mb-6">
        <div class="bg-white rounded-xl shadow-lg p-6">
            <h2 class="text-lg font-semibold mb-4">分析结果</h2>
            <div id="results-content"></div>
        </div>
    </div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <h2 class="text-lg font-semibold mb-4">最近错题</h2>
        <div id="recent-wrongs"></div>
    </div>
</div>

<script>
let selectedChildId = null;

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', () => {
    loadChildren();
    loadStats();
    loadRecentWrongs();
});

function loadChildren() {
    fetch('/api/children')
        .then(r => r.json())
        .then(children => {
            const list = document.getElementById('children-list');
            list.innerHTML = '';
            children.forEach(c => {
                const card = document.createElement('div');
                card.className = 'child-card';
                card.innerHTML = '<span class="text-xl mr-2">' + c.avatar + '</span><span class="font-medium">' + c.name + '</span>';
                card.onclick = () => selectChild(c.id, card);
                list.appendChild(card);
            });
        });
}

function loadStats() {
    fetch('/api/stats')
        .then(r => r.json())
        .then(stats => {
            const overview = document.getElementById('stats-overview');
            overview.innerHTML = `
                <div class="stat-card">
                    <div class="text-3xl font-bold text-gray-800">${stats.total}</div>
                    <div class="text-sm text-gray-500">错题总数</div>
                </div>
                <div class="stat-card">
                    <div class="text-3xl font-bold text-red-500">${stats.new}</div>
                    <div class="text-sm text-gray-500">待学习</div>
                </div>
                <div class="stat-card">
                    <div class="text-3xl font-bold text-green-500">${stats.mastered}</div>
                    <div class="text-sm text-gray-500">已掌握</div>
                </div>
            `;
        });
}

function loadRecentWrongs() {
    fetch('/api/wrongs?limit=5')
        .then(r => r.json())
        .then(items => {
            const container = document.getElementById('recent-wrongs');
            if (items.length === 0) {
                container.innerHTML = '<p class="text-gray-400 text-center py-4">暂无错题记录</p>';
                return;
            }
            container.innerHTML = items.map(item => `
                <div class="border-l-4 border-red-400 bg-red-50 p-3 mb-2 rounded">
                    <div class="text-sm text-gray-600">${item.child_name || '未知'}</div>
                    <div class="font-medium">${(item.problem_content || '').substring(0, 60)}...</div>
                    <div class="text-sm text-gray-500 mt-1">答案: ${item.child_answer} | 正确: ${item.correct_answer}</div>
                </div>
            `).join('');
        });
}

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

    document.getElementById('upload-text').textContent = 'AI 分析中...';
    zone.style.pointerEvents = 'none';

    fetch('/api/upload', { method: 'POST', body: formData })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showResults(data);
                loadStats();
                loadRecentWrongs();
            } else {
                alert('错误: ' + data.error);
            }
            document.getElementById('upload-text').textContent = '点击或拖拽上传作业照片';
            zone.style.pointerEvents = 'auto';
        })
        .catch(err => {
            alert('上传失败: ' + err.message);
            document.getElementById('upload-text').textContent = '点击或拖拽上传作业照片';
            zone.style.pointerEvents = 'auto';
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
    
    if (data.wrong_items && data.wrong_items.length > 0) {
        html += '<h3 class="font-semibold mt-4 mb-2 text-red-600">错题详情</h3>';
        data.wrong_items.forEach(item => {
            html += '<div class="bg-red-50 border-l-4 border-red-400 p-3 mb-2 rounded">';
            html += '<div class="font-medium">' + item.content + '</div>';
            html += '<div class="text-sm text-gray-600 mt-1">孩子答案: <span class="text-red-500">' + item.child_answer + '</span> | 正确答案: <span class="text-green-500">' + item.correct_answer + '</span></div>';
            html += '</div>';
        });
    }
    
    if (data.correct === data.total) {
        html += '<div class="text-center py-4"><span class="text-4xl">🎉</span><p class="text-green-600 font-medium mt-2">全部正确！太棒了！</p></div>';
    }
    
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
        child_id = request.args.get('child_id', type=int)
        stats = get_stats(child_id)
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/wrongs")
def api_wrongs():
    """获取错题列表"""
    try:
        child_id = request.args.get('child_id', type=int)
        limit = request.args.get('limit', 50, type=int)
        items = get_wrong_answers(child_id, limit)
        return jsonify(items)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/upload", methods=["POST"])
def api_upload():
    """处理上传（模拟AI分析）"""
    try:
        photo = request.files.get("photo")
        child_id = request.form.get("child_id", type=int)
        
        if not child_id:
            return jsonify({"success": False, "error": "请选择孩子"}), 400
        
        # ===== 模拟 AI 分析结果 =====
        # 实际部署时，这里需要调用 OpenAI/Claude Vision API
        mock_problems = [
            {"content": "5 + 3 = ?", "child_answer": "7", "correct_answer": "8", "is_correct": False, "topic": "加减法"},
            {"content": "10 - 4 = ?", "child_answer": "6", "correct_answer": "6", "is_correct": True, "topic": "加减法"},
            {"content": "小明有5个苹果，小红有3个，一共有多少个？", "child_answer": "7", "correct_answer": "8", "is_correct": False, "topic": "求总数问题"},
            {"content": "3 × 4 = ?", "child_answer": "12", "correct_answer": "12", "is_correct": True, "topic": "乘除法"},
            {"content": "15 ÷ 3 = ?", "child_answer": "4", "correct_answer": "5", "is_correct": False, "topic": "乘除法"},
        ]
        
        # 匹配知识点
        conn = get_db_connection()
        cursor = conn.cursor()
        
        wrong_items = []
        for p in mock_problems:
            if not p["is_correct"]:
                # 查找知识点
                cursor.execute("SELECT id FROM knowledge_points WHERE name = %s LIMIT 1", (p.get("topic"),))
                kp_row = cursor.fetchone()
                kp_id = kp_row[0] if kp_row else None
                
                wrong_id = add_wrong_answer(
                    child_id, 
                    p["content"], 
                    p["child_answer"], 
                    p["correct_answer"],
                    kp_id
                )
                wrong_items.append({"id": wrong_id, **p})
        
        conn.close()
        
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
    try:
        conn = get_db_connection()
        conn.close()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"
    
    return jsonify({
        "status": "ok",
        "database": db_status,
        "time": datetime.now().isoformat()
    })

@app.route("/api/clear", methods=["POST"])
def api_clear():
    """清空所有错题数据"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 清空错题表
        cursor.execute("DELETE FROM wrong_answers")
        deleted_count = cursor.rowcount
        
        # 清空批次表
        cursor.execute("DELETE FROM homework_batches")
        
        # 重置自增序列
        cursor.execute("ALTER SEQUENCE wrong_answers_id_seq RESTART WITH 1")
        cursor.execute("ALTER SEQUENCE homework_batches_id_seq RESTART WITH 1")
        
        conn.commit()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": f"已清空 {deleted_count} 条错题记录"
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

# Vercel 入口
handler = app

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
