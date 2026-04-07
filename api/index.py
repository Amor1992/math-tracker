#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Math Tracker Web API - Vercel Serverless Function (Simplified)
"""

from flask import Flask, request, jsonify, send_file
import os
import sys
import tempfile
import shutil
from datetime import datetime
from pathlib import Path

app = Flask(__name__)

# Paths
BASE_DIR = Path(__file__).parent.parent if os.environ.get("VERCEL") else Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

# Ensure directories exist
for d in [DATA_DIR, OUTPUT_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Add to path
sys.path.insert(0, str(BASE_DIR))

# Import modules (they will be loaded dynamically)
def get_modules():
    import importlib.util
    spec = importlib.util.spec_from_file_location("math_tracker", str(BASE_DIR / "math_tracker.py"))
    math_tracker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(math_tracker)
    
    spec = importlib.util.spec_from_file_location("homework_processor", str(BASE_DIR / "homework_processor.py"))
    homework_processor = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(homework_processor)
    
    spec = importlib.util.spec_from_file_location("dashboard_generator", str(BASE_DIR / "dashboard_generator.py"))
    dashboard_generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dashboard_generator)
    
    spec = importlib.util.spec_from_file_location("lesson_generator", str(BASE_DIR / "lesson_generator.py"))
    lesson_generator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lesson_generator)
    
    return math_tracker, homework_processor, dashboard_generator, lesson_generator

HTML_INDEX = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Math Tracker</title>
<script src="https://cdn.tailwindcss.com"></script>
<style>
body { font-family: system-ui, sans-serif; background: #f5f7fa; min-height: 100vh; }
.upload-zone { border: 3px dashed #cbd5e1; border-radius: 16px; padding: 40px; text-align: center; cursor: pointer; transition: all 0.3s; }
.upload-zone:hover { border-color: #667eea; background: #f0f4ff; }
.btn-primary { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px 24px; border-radius: 8px; border: none; cursor: pointer; font-weight: 600; }
.btn-primary:hover { transform: translateY(-2px); }
.child-card { border-left: 4px solid #ddd; padding: 12px; margin: 8px 0; cursor: pointer; transition: all 0.2s; background: white; border-radius: 8px; }
.child-card:hover { border-left-color: #667eea; }
.child-card.selected { border-left-color: #27ae60; background: #f0fff0; }
</style>
</head>
<body class="p-4">
<div class="max-w-4xl mx-auto">
    <div class="text-center py-8">
        <h1 class="text-3xl font-bold text-gray-800">Math Tracker</h1>
        <p class="text-gray-600">Upload homework photo to analyze and track mistakes</p>
    </div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <h2 class="text-lg font-semibold mb-4">Select Child</h2>
        <div id="children-list" class="grid grid-cols-2 gap-4"></div>
        <input type="hidden" id="selected-child" value="">
    </div>

    <div class="bg-white rounded-xl shadow-lg p-6 mb-6">
        <div class="upload-zone" id="upload-zone" onclick="document.getElementById('photo-input').click()">
            <svg class="w-16 h-16 mx-auto mb-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 00-2.828 1.172l-.707-.707a2 2 0 00-.387-1.172l.707-.707a2 2 0 00-.387 1.172l.707-.707a2 2 0 00-2.828 1.172l-.707.707a2 2 0 00-.387 1.172l.707.707a2 2 0 002.828 1.172l.707-.707a2 2 0 00.387-1.172l-.707-.707a2 2 0 00-.387 1.172z"></path>
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a1 1 0 011-1h10a1 1 0 011 1v1m-4 3a1 1 0 011-1h8a1 1 0 011 1v1"></path>
            </svg>
            <p class="text-gray-600" id="upload-text">Click or drag to upload photo</p>
            <input type="file" id="photo-input" accept="image/*" style="display: none;">
        </div>
    </div>

    <div id="results" class="hidden">
        <div class="bg-white rounded-xl shadow-lg p-6">
            <h2 class="text-lg font-semibold mb-4">Analysis Results</h2>
            <div id="results-content"></div>
        </div>
    </div>

    <div class="text-center mt-8">
        <a href="/dashboard" class="text-purple-600 hover:underline">View Dashboard</a>
        <span class="mx-4 text-gray-400">|</span>
        <a href="/lessons" class="text-purple-600 hover:underline">View Lessons</a>
    </div>
</div>

<script>
let selectedChildId = null;

// Load children on page load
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
    });

function selectChild(id, element) {
    document.querySelectorAll('.child-card').forEach(c => c.classList.remove('selected'));
    element.classList.add('selected');
    selectedChildId = id;
    document.getElementById('selected-child').value = id;
}

// Drag and drop
const zone = document.getElementById('upload-zone');
zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('border-purple-500'); });
zone.addEventListener('dragleave', () => zone.classList.remove('border-purple-500'));
zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('border-purple-500');
    const file = e.dataTransfer.files[0];
    if (file && selectedChildId) uploadPhoto(file);
    else if (!selectedChildId) alert('Please select a child first!');
});

document.getElementById('photo-input').addEventListener('change', e => {
    const file = e.target.files[0];
    if (file && selectedChildId) uploadPhoto(file);
    else if (!selectedChildId) alert('Please select a child first!');
});

function uploadPhoto(file) {
    const formData = new FormData();
    formData.append('photo', file);
    formData.append('child_id', selectedChildId);
    formData.append('source', 'Web Upload');

    document.getElementById('upload-text').textContent = 'Processing...';
    document.getElementById('upload-zone').style.pointerEvents = 'none';

    fetch('/api/upload', { method: 'POST', body: formData })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showResults(data);
            } else {
                alert('Error: ' + data.error);
            }
            document.getElementById('upload-text').textContent = 'Click or drag to upload photo';
            document.getElementById('upload-zone').style.pointerEvents = 'auto';
        })
        .catch(err => {
            alert('Upload failed: ' + err.message);
            document.getElementById('upload-text').textContent = 'Click or drag to upload photo';
            document.getElementById('upload-zone').style.pointerEvents = 'auto';
        });
}

function showResults(data) {
    const resultsDiv = document.getElementById('results');
    const content = document.getElementById('results-content');
    
    let html = '<div class="grid grid-cols-3 gap-4 mb-4">';
    html += '<div class="bg-gray-100 rounded-lg p-4 text-center"><div class="text-2xl font-bold">' + data.total + '</div><div class="text-sm text-gray-600">Total</div></div>';
    html += '<div class="bg-green-100 rounded-lg p-4 text-center"><div class="text-2xl font-bold text-green-600">' + data.correct + '</div><div class="text-sm text-gray-600">Correct</div></div>';
    html += '<div class="bg-red-100 rounded-lg p-4 text-center"><div class="text-2xl font-bold text-red-600">' + data.wrong + '</div><div class="text-sm text-gray-600">Wrong</div></div>';
    html += '</div>';
    
    if (data.wrong_items && data.wrong_items.length > 0) {
        html += '<h3 class="font-semibold mt-4 mb-2">Wrong Answers</h3>';
        data.wrong_items.forEach(item => {
            html += '<div class="bg-red-50 border-l-4 border-red-400 p-3 mb-2 rounded">';
            html += '<div class="font-medium">' + item.content.substring(0, 50) + '...</div>';
            html += '<div class="text-sm text-gray-600">Answered: ' + item.child_answer + ' | Correct: ' + item.correct_answer + '</div>';
            html += '</div>';
        });
    }
    
    content.innerHTML = html;
    resultsDiv.classList.remove('hidden');
}
</script>
</body>
</html>
"""

@app.route("/api/children")
def api_children():
    """Get children list"""
    try:
        modules = get_modules()
        children = modules["math_tracker"].get_children()
        return jsonify([{"id": c["id"], "name": c["name"], "avatar": c["avatar"]} for c in children])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/upload", methods=["POST"])
def api_upload():
    """Handle photo upload and processing"""
    try:
        modules = get_modules()
        mt = modules["math_tracker"]
        hp = modules["homework_processor"]
        
        photo = request.files.get("photo")
        child_id = int(request.form.get("child_id"))
        source = request.form.get("source", "Web Upload")
        
        if not photo or not child_id:
            return jsonify({"success": False, "error": "Missing photo or child_id"}), 400
        
        # Save photo
        photo_path = DATA_DIR / "photos" / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{photo.filename}"
        photo.save(str(photo_path))
        
        # For demo: return mock data
        # In production, this would call AI vision API
        mock_analysis = {
            "problems": [
                {"content": "5 + 3 = ?", "child_answer": "7", "correct_answer": "8", "is_correct": False, "problem_type": "calculation", "keywords": ["addition"]},
                {"content": "10 - 4 = ?", "child_answer": "6", "correct_answer": "6", "is_correct": True, "problem_type": "calculation", "keywords": ["subtraction"]},
            ]
        }
        
        # Process homework
        result = hp.process_from_ai_analysis(
            photo_path=str(photo_path),
            child_id=child_id,
            ai_analysis=mock_analysis,
            source=source
        )
        
        return jsonify({
            "success": True,
            "batch_id": result["batch_id"],
            "total": result["total"],
            "correct": result["correct"],
            "wrong": result["wrong"],
            "wrong_items": [{"content": w["content"], "child_answer": w["child_answer"], "correct_answer": w["correct_answer"]} for w in result["wrong_items"]]
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/dashboard")
def dashboard():
    """Serve dashboard HTML"""
    dashboard_path = OUTPUT_DIR / "dashboard" / "dashboard_all.html"
    if dashboard_path.exists():
        return send_file(str(dashboard_path))
    return "Dashboard not found. Please process some homework first.", 404

@app.route("/lessons")
def lessons():
    """List all lessons"""
    lessons_dir = OUTPUT_DIR / "lessons"
    lessons = list(lessons_dir.glob("*.html")) if lessons_dir.exists() else []
    
    html = """
<!DOCTYPE html>
<html><head><title>Lessons</title>
<link href="https://cdn.tailwindcss.com" rel="stylesheet"></head>
<body class="p-8 bg-gray-100">
<h1 class="text-2xl font-bold mb-4">Generated Lessons</h1>
<div class="grid gap-4">
"""
    for lesson in sorted(lessons, reverse=True)[:10]:
        name = lesson.stem
        html += f'<a href="/lesson/{name}" class="bg-white p-4 rounded-lg shadow hover:shadow-lg">{name}</a>'
    
    html += "</div></body></html>"
    return html

@app.route("/lesson/<filename>")
def serve_lesson(filename):
    """Serve a specific lesson"""
    lesson_path = OUTPUT_DIR / "lessons" / f"{filename}.html"
    if lesson_path.exists():
        return send_file(str(lesson_path))
    return "Lesson not found", 404

# Initialize on first run
def init_on_first_run():
    """Initialize database on first run"""
    db_path = BASE_DIR / "data" / "math_tracker.db"
    if not db_path.exists():
        try:
            modules = get_modules()
            modules["math_tracker"].init_db()
            modules["dashboard_generator"].update_all_dashboards()
        except:
            pass

# For Vercel
handler = app

if __name__ == "__main__":
    init_on_first_run()
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
