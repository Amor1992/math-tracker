#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Math Tracker Web API - Vercel + Neon PostgreSQL + GLM-4V
"""

import os
import sys
import json
import base64
import requests
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify, render_template_string
import psycopg2
from psycopg2.extras import RealDictCursor

app = Flask(__name__)

# ========== 配置 ==========
DATABASE_URL = os.environ.get('DATABASE_URL')
GLM_API_KEY = os.environ.get('GLM_API_KEY', '7fb6adf2397641349a14ad9fa6746bc0.sWRVBa7l57Qi3TKu')
GLM_API_URL = os.environ.get('GLM_API_URL', 'https://open.bigmodel.cn/api/paas/v4/chat/completions')

# ========== 数据库函数 ==========

def get_db_connection():
    """获取 PostgreSQL 连接"""
    if not DATABASE_URL:
        raise Exception('DATABASE_URL environment variable not set')
    return psycopg2.connect(DATABASE_URL)

def init_database():
    """初始化数据库表结构"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 孩子表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS children (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            birth_year INTEGER DEFAULT 2018,
            grade INTEGER DEFAULT 2,
            avatar TEXT
        )
    """)
    
    # 知识点表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_points (
            id SERIAL PRIMARY KEY,
            code TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            keywords TEXT
        )
    """)
    
    # 错题表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS wrong_answers (
            id SERIAL PRIMARY KEY,
            child_id INTEGER REFERENCES children(id),
            problem_content TEXT NOT NULL,
            child_answer TEXT,
            correct_answer TEXT,
            knowledge_point_id INTEGER REFERENCES knowledge_points(id),
            status TEXT DEFAULT 'new',
            lesson_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 批次表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS homework_batches (
            id SERIAL PRIMARY KEY,
            child_id INTEGER REFERENCES children(id),
            total INTEGER DEFAULT 0,
            correct INTEGER DEFAULT 0,
            wrong INTEGER DEFAULT 0,
            source TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 插入初始数据
    cursor.execute("""
        INSERT INTO children (id, name, grade, avatar) VALUES
        (1, '大宝', 2, '🦁'),
        (2, '二宝', 2, '🐰')
        ON CONFLICT (id) DO NOTHING
    """)
    
    cursor.execute("""
        INSERT INTO knowledge_points (code, name, category, keywords) VALUES
        ('2A-001', '20以内加减法', '计算', '加法,减法'),
        ('2A-002', '100以内加减法', '计算', '加法,减法,进位,退位'),
        ('2A-003', '表内乘法', '计算', '乘法,乘法口诀'),
        ('2A-004', '表内除法', '计算', '除法,平均分'),
        ('2W-001', '求总数问题', '应用题', '一共,总共,合计'),
        ('2W-002', '求剩余问题', '应用题', '还剩,剩下,还有'),
        ('2W-003', '求相差问题', '应用题', '比多,比少,相差'),
        ('2W-004', '倍数问题', '应用题', '倍,是几倍'),
        ('2W-005', '平均分问题', '应用题', '平均,每份')
        ON CONFLICT (code) DO NOTHING
    """)
    
    conn.commit()
    conn.close()

def get_children():
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute("SELECT * FROM children ORDER BY id")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_stats(child_id=None):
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
    
    conn.close()
    return {'total': total, 'new': new_count, 'mastered': mastered}

def add_wrong_answer(child_id, problem_content, child_answer, correct_answer, kp_name=None):
    """添加错题"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 查找知识点
    kp_id = None
    if kp_name:
        cursor.execute("SELECT id FROM knowledge_points WHERE name = %s LIMIT 1", (kp_name,))
        row = cursor.fetchone()
        if row:
            kp_id = row[0]
    
    cursor.execute("""
        INSERT INTO wrong_answers (child_id, problem_content, child_answer, correct_answer, knowledge_point_id)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """, (child_id, problem_content, child_answer, correct_answer, kp_id))
    wrong_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return wrong_id

def add_batch(child_id, total, correct, wrong, source=None):
    """添加批次记录"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO homework_batches (child_id, total, correct, wrong, source)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """, (child_id, total, correct, wrong, source))
    batch_id = cursor.fetchone()[0]
    conn.commit()
    conn.close()
    return batch_id

def get_wrong_answers(child_id=None, limit=20):
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    
    if child_id:
        cursor.execute("""
            SELECT w.*, c.name as child_name, k.name as kp_name
            FROM wrong_answers w
            LEFT JOIN children c ON w.child_id = c.id
            LEFT JOIN knowledge_points k ON w.knowledge_point_id = k.id
            WHERE w.child_id = %s
            ORDER BY w.created_at DESC
            LIMIT %s
        """, (child_id, limit))
    else:
        cursor.execute("""
            SELECT w.*, c.name as child_name, k.name as kp_name
            FROM wrong_answers w
            LEFT JOIN children c ON w.child_id = c.id
            LEFT JOIN knowledge_points k ON w.knowledge_point_id = k.id
            ORDER BY w.created_at DESC
            LIMIT %s
        """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# 初始化数据库
try:
    init_database()
except Exception as e:
    print(f"Database init error: {e}")

# ========== GLM-4V 视觉识别 ==========

def analyze_homework_with_glm(image_base64):
    """
    使用 GLM-4V 分析作业图片
    """
    prompt = """你是一个小学数学作业批改助手。请分析这张作业图片，识别所有题目并判断对错。

请严格按照以下 JSON 格式返回结果，不要添加任何其他文字：

{
  "problems": [
    {
      "content": "完整的题目内容",
      "child_answer": "孩子写的答案（只写数字或答案部分）",
      "correct_answer": "正确答案（数字）",
      "is_correct": true或false,
      "knowledge_point": "知识点名称（如：20以内加减法、求总数问题等）"
    }
  ]
}

注意事项：
1. 如果是计算题（如 5+3=），content 写完整算式，child_answer 和 correct_answer 只写结果数字
2. 如果是应用题，content 写完整题目，child_answer 和 correct_answer 写最终答案
3. 知识点要准确匹配：20以内加减法、100以内加减法、表内乘法、表内除法、求总数问题、求剩余问题、求相差问题、倍数问题、平均分问题
4. 如果无法识别某道题，跳过它
5. 必须返回合法的 JSON 格式"""

    headers = {
        "Authorization": f"Bearer {GLM_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "glm-4v-flash",
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    }
                ]
            }
        ],
        "max_tokens": 2000
    }
    
    try:
        response = requests.post(GLM_API_URL, headers=headers, json=payload, timeout=60)
        response.raise_for_status()
        result = response.json()
        
        # 提取返回内容
        content = result['choices'][0]['message']['content']
        
        # 尝试解析 JSON
        # 去除可能的 markdown 代码块标记
        content = content.strip()
        if content.startswith('```'):
            content = content.split('\n', 1)[1]  # 去掉第一行
        if content.endswith('```'):
            content = content.rsplit('\n', 1)[0]  # 去掉最后一行
        content = content.strip()
        
        # 找到 JSON 部分
        start = content.find('{')
        end = content.rfind('}') + 1
        if start >= 0 and end > start:
            json_str = content[start:end]
            return json.loads(json_str)
        else:
            return {"problems": [], "error": "无法解析返回内容"}
            
    except Exception as e:
        print(f"GLM API error: {e}")
        return {"problems": [], "error": str(e)}

# ========== HTML 页面 ==========

HTML_PAGE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Math Tracker</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>
.upload-zone{border:3px dashed #cbd5e1;border-radius:16px;padding:40px;text-align:center;cursor:pointer;transition:all .3s}
.upload-zone:hover{border-color:#667eea;background:#f8faff}
.child-card{border-left:4px solid #ddd;padding:12px;margin:8px 0;cursor:pointer;background:white;border-radius:8px;transition:all .2s}
.child-card:hover{border-left-color:#667eea}
.child-card.selected{border-left-color:#10b981;background:#ecfdf5}
.stat-card{background:white;border-radius:12px;padding:16px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.05)}
</style>
</head>
<body class="bg-gray-100 min-h-screen p-4">
<div class="max-w-4xl mx-auto">
    <div class="text-center py-6">
        <h1 class="text-2xl font-bold text-gray-800">📚 Math Tracker</h1>
        <p class="text-gray-600 text-sm">小学数学错题追踪 · AI 智能识别</p>
    </div>

    <div class="grid grid-cols-3 gap-3 mb-4" id="stats"></div>

    <div class="bg-white rounded-xl shadow p-4 mb-4">
        <h2 class="font-semibold mb-3">选择孩子</h2>
        <div id="children-list" class="grid grid-cols-2 gap-3"></div>
    </div>

    <div class="bg-white rounded-xl shadow p-4 mb-4">
        <div class="upload-zone" id="upload-zone">
            <div class="text-5xl mb-3">📷</div>
            <p id="upload-text">点击或拖拽上传作业照片</p>
            <p class="text-xs text-gray-400 mt-2">AI 自动识别题目并批改</p>
            <input type="file" id="photo-input" accept="image/*" style="display:none">
        </div>
    </div>

    <div id="results" class="hidden bg-white rounded-xl shadow p-4 mb-4"></div>

    <div class="bg-white rounded-xl shadow p-4">
        <h2 class="font-semibold mb-3">最近错题</h2>
        <div id="wrongs-list"></div>
    </div>
</div>

<script>
let selectedChild = null;

document.addEventListener('DOMContentLoaded', () => {
    loadChildren();
    loadStats();
    loadWrongs();
});

function loadChildren() {
    fetch('/api/children').then(r => r.json()).then(list => {
        const el = document.getElementById('children-list');
        el.innerHTML = list.map(c => 
            `<div class="child-card" onclick="selectChild(${c.id},this)">
                <span class="text-xl mr-2">${c.avatar}</span>
                <span class="font-medium">${c.name}</span>
            </div>`
        ).join('');
    });
}

function selectChild(id, el) {
    document.querySelectorAll('.child-card').forEach(c => c.classList.remove('selected'));
    el.classList.add('selected');
    selectedChild = id;
}

function loadStats() {
    fetch('/api/stats').then(r => r.json()).then(s => {
        document.getElementById('stats').innerHTML = `
            <div class="stat-card"><div class="text-2xl font-bold">${s.total}</div><div class="text-xs text-gray-500">错题总数</div></div>
            <div class="stat-card"><div class="text-2xl font-bold text-red-500">${s.new}</div><div class="text-xs text-gray-500">待学习</div></div>
            <div class="stat-card"><div class="text-2xl font-bold text-green-500">${s.mastered}</div><div class="text-xs text-gray-500">已掌握</div></div>
        `;
    });
}

function loadWrongs() {
    fetch('/api/wrongs?limit=5').then(r => r.json()).then(list => {
        const el = document.getElementById('wrongs-list');
        if (!list.length) {
            el.innerHTML = '<p class="text-gray-400 text-center py-4">暂无错题</p>';
            return;
        }
        el.innerHTML = list.map(w => `
            <div class="border-l-4 border-red-400 bg-red-50 p-3 mb-2 rounded text-sm">
                <div class="text-gray-500">${w.child_name || ''}</div>
                <div class="font-medium">${(w.problem_content||'').substring(0,50)}...</div>
                <div class="text-gray-500 mt-1">答案: ${w.child_answer} | 正确: ${w.correct_answer}</div>
            </div>
        `).join('');
    });
}

// 上传处理
const zone = document.getElementById('upload-zone');
const input = document.getElementById('photo-input');

zone.onclick = () => input.click();
zone.ondragover = e => { e.preventDefault(); zone.style.borderColor = '#667eea'; };
zone.ondragleave = () => zone.style.borderColor = '#cbd5e1';
zone.ondrop = e => {
    e.preventDefault();
    zone.style.borderColor = '#cbd5e1';
    if (e.dataTransfer.files[0]) uploadFile(e.dataTransfer.files[0]);
};

input.onchange = e => { if (e.target.files[0]) uploadFile(e.target.files[0]); };

function uploadFile(file) {
    if (!selectedChild) { alert('请先选择孩子！'); return; }
    
    const formData = new FormData();
    formData.append('photo', file);
    formData.append('child_id', selectedChild);
    
    document.getElementById('upload-text').textContent = 'AI 分析中，请稍候...';
    zone.style.pointerEvents = 'none';
    
    fetch('/api/upload', { method: 'POST', body: formData })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showResults(data);
                loadStats();
                loadWrongs();
            } else {
                alert('错误: ' + (data.error || '未知错误'));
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
    const el = document.getElementById('results');
    let html = `
        <div class="grid grid-cols-3 gap-3 mb-4">
            <div class="bg-gray-100 rounded-lg p-3 text-center"><div class="text-xl font-bold">${data.total}</div><div class="text-xs text-gray-600">总题数</div></div>
            <div class="bg-green-100 rounded-lg p-3 text-center"><div class="text-xl font-bold text-green-600">${data.correct}</div><div class="text-xs text-gray-600">正确</div></div>
            <div class="bg-red-100 rounded-lg p-3 text-center"><div class="text-xl font-bold text-red-600">${data.wrong}</div><div class="text-xs text-gray-600">错误</div></div>
        </div>
    `;
    
    if (data.wrong_items && data.wrong_items.length) {
        html += '<h3 class="font-semibold text-red-600 mb-2">❌ 错题详情</h3>';
        data.wrong_items.forEach(w => {
            html += `<div class="bg-red-50 border-l-4 border-red-400 p-3 mb-2 rounded">
                <div class="font-medium">${w.content}</div>
                <div class="text-sm text-gray-600 mt-1">答案: <span class="text-red-500">${w.child_answer}</span> | 正确: <span class="text-green-500">${w.correct_answer}</span></div>
            </div>`;
        });
    }
    
    if (data.correct === data.total && data.total > 0) {
        html += '<div class="text-center py-3 text-2xl">🎉 全对！太棒了！</div>';
    }
    
    el.innerHTML = html;
    el.classList.remove('hidden');
}
</script>
</body>
</html>
"""

# ========== API 路由 ==========

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/api/children")
def api_children():
    try:
        return jsonify(get_children())
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/stats")
def api_stats():
    try:
        child_id = request.args.get('child_id', type=int)
        return jsonify(get_stats(child_id))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/wrongs")
def api_wrongs():
    try:
        child_id = request.args.get('child_id', type=int)
        limit = request.args.get('limit', 20, type=int)
        return jsonify(get_wrong_answers(child_id, limit))
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/upload", methods=["POST"])
def api_upload():
    """处理作业上传 - 调用 GLM-4V 识别"""
    try:
        photo = request.files.get("photo")
        child_id = request.form.get("child_id", type=int)
        source = request.form.get("source", "Web上传")
        
        if not child_id:
            return jsonify({"success": False, "error": "请选择孩子"}), 400
        
        if not photo:
            return jsonify({"success": False, "error": "请上传照片"}), 400
        
        # 转换图片为 base64
        image_data = photo.read()
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # 调用 GLM-4V 分析
        analysis = analyze_homework_with_glm(image_base64)
        
        if "error" in analysis and analysis.get("problems") == []:
            return jsonify({"success": False, "error": analysis["error"]}), 500
        
        problems = analysis.get("problems", [])
        
        # 处理结果
        total = len(problems)
        correct_count = sum(1 for p in problems if p.get("is_correct"))
        wrong_count = total - correct_count
        wrong_items = []
        
        # 记录错题
        for p in problems:
            if not p.get("is_correct"):
                wrong_id = add_wrong_answer(
                    child_id=child_id,
                    problem_content=p.get("content", ""),
                    child_answer=str(p.get("child_answer", "")),
                    correct_answer=str(p.get("correct_answer", "")),
                    kp_name=p.get("knowledge_point")
                )
                wrong_items.append({**p, "id": wrong_id})
        
        # 记录批次
        add_batch(child_id, total, correct_count, wrong_count, source)
        
        return jsonify({
            "success": True,
            "total": total,
            "correct": correct_count,
            "wrong": wrong_count,
            "wrong_items": wrong_items
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/clear", methods=["POST"])
def api_clear():
    """清空所有数据"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM wrong_answers")
        cursor.execute("DELETE FROM homework_batches")
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "数据已清空"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/health")
def health():
    try:
        conn = get_db_connection()
        conn.close()
        db = "ok"
    except Exception as e:
        db = f"error: {e}"
    return jsonify({"status": "ok", "database": db})

# Vercel 入口
handler = app

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
