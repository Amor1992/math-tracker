#!/usr/bin/env python3
"""
看板生成器 - HTML进度看板
展示错题分布、知识薄弱点、解决进度
"""

from pathlib import Path
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional
import json

BASE_DIR = Path(__file__).parent.absolute()
DASHBOARD_DIR = BASE_DIR / "output" / "dashboard"

# 从核心模块导入
from math_tracker import (
    get_children, get_wrong_answers, get_wrong_stats,
    get_all_knowledge_points
)

DASHBOARD_STYLE = """
<style>
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
    padding: 20px;
}
.dashboard {
    max-width: 1200px;
    margin: 0 auto;
}
.header {
    text-align: center;
    color: white;
    margin-bottom: 30px;
}
.header h1 {
    font-size: 2.5em;
    margin-bottom: 10px;
}
.header .date {
    opacity: 0.8;
    font-size: 1.1em;
}
.grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
    gap: 20px;
}
.card {
    background: white;
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.1);
    transition: transform 0.2s;
}
.card:hover {
    transform: translateY(-5px);
}
.card h2 {
    font-size: 1.3em;
    margin-bottom: 15px;
    color: #333;
    display: flex;
    align-items: center;
    gap: 10px;
}
.card h2 .icon {
    font-size: 1.5em;
}
.stat-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px 0;
    border-bottom: 1px solid #eee;
}
.stat-row:last-child {
    border-bottom: none;
}
.stat-label {
    color: #666;
    font-size: 0.95em;
}
.stat-value {
    font-weight: bold;
    font-size: 1.2em;
    color: #333;
}
.stat-value.new { color: #e74c3c; }
.stat-value.learning { color: #f39c12; }
.stat-value.mastered { color: #27ae60; }
.progress-bar {
    width: 100%;
    height: 20px;
    background: #ecf0f1;
    border-radius: 10px;
    overflow: hidden;
    margin-top: 10px;
}
.progress-fill {
    height: 100%;
    border-radius: 10px;
    transition: width 0.5s ease;
}
.progress-fill.red { background: linear-gradient(90deg, #e74c3c, #c0392b); }
.progress-fill.orange { background: linear-gradient(90deg, #f39c12, #e67e22); }
.progress-fill.green { background: linear-gradient(90deg, #27ae60, #2ecc71); }
.child-card {
    border-left: 4px solid #667eea;
}
.child-card.child-1 { border-left-color: #3498db; }
.child-card.child-2 { border-left-color: #e74c3c; }
.avatar {
    font-size: 2em;
    margin-right: 10px;
}
.kp-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px;
    margin: 5px 0;
    background: #f8f9fa;
    border-radius: 8px;
}
.kp-name {
    font-size: 0.9em;
    color: #333;
}
.kp-count {
    background: #e74c3c;
    color: white;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.85em;
}
.kp-count.medium { background: #f39c12; }
.kp-count.low { background: #95a5a6; }
.recent-list {
    list-style: none;
}
.recent-item {
    padding: 12px;
    margin: 8px 0;
    background: #f8f9fa;
    border-radius: 8px;
    font-size: 0.9em;
}
.recent-item .title {
    font-weight: 500;
    color: #333;
    margin-bottom: 5px;
}
.recent-item .meta {
    font-size: 0.8em;
    color: #999;
}
.badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 0.75em;
    margin-left: 8px;
}
.badge.new { background: #fee; color: #c00; }
.badge.learning { background: #ffeaa7; color: #d68910; }
.badge.mastered { background: #d5f5e3; color: #1e8449; }
.chart-container {
    height: 200px;
    position: relative;
}
.pie-chart {
    width: 150px;
    height: 150px;
    border-radius: 50%;
    margin: 0 auto;
}
.legend {
    display: flex;
    justify-content: center;
    gap: 20px;
    margin-top: 15px;
    flex-wrap: wrap;
}
.legend-item {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 0.85em;
}
.legend-color {
    width: 12px;
    height: 12px;
    border-radius: 3px;
}
.footer {
    text-align: center;
    color: rgba(255,255,255,0.7);
    margin-top: 30px;
    font-size: 0.9em;
}
</style>
"""

class DashboardGenerator:
    """看板生成器"""
    
    def __init__(self):
        DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    
    def generate_dashboard(self, child_id: int = None) -> str:
        """
        生成看板HTML
        child_id: 指定孩子ID，None表示汇总看板
        """
        stats = get_wrong_stats(child_id)
        children = get_children()
        recent_wrongs = get_wrong_answers(child_id, limit=10)
        knowledge_points = get_all_knowledge_points(grade=2)
        
        html = self._build_html(stats, children, recent_wrongs, 
                                knowledge_points, child_id)
        
        # 保存文件
        filename = f"dashboard_child_{child_id}.html" if child_id else "dashboard_all.html"
        filepath = DASHBOARD_DIR / filename
        filepath.write_text(html, encoding='utf-8')
        
        return str(filepath)
    
    def _build_html(self, stats: Dict, children: List[Dict], 
                    recent: List[Dict], kps: List[Dict],
                    child_id: Optional[int]) -> str:
        """构建HTML"""
        
        # 计算进度
        total = stats['total']
        new_count = stats['by_status'].get('new', 0)
        learning_count = stats['by_status'].get('learning', 0)
        mastered_count = stats['by_status'].get('mastered', 0)
        
        mastery_rate = (mastered_count / total * 100) if total > 0 else 0
        
        # 孩子卡片
        children_cards = ""
        for child in children:
            if child_id and child['id'] != child_id:
                continue
            child_stats = get_wrong_stats(child['id'])
            child_total = child_stats['total']
            child_mastered = child_stats['by_status'].get('mastered', 0)
            child_rate = (child_mastered / child_total * 100) if child_total > 0 else 0
            
            children_cards += f'''
        <div class="card child-card child-{child['id']}">
          <h2><span class="avatar">{child['avatar']}</span>{child['name']}的学习进度</h2>
          
          <div class="stat-row">
            <span class="stat-label">错题总数</span>
            <span class="stat-value">{child_total}</span>
          </div>
          <div class="stat-row">
            <span class="stat-label">已掌握</span>
            <span class="stat-value mastered">{child_mastered}</span>
          </div>
          
          <div style="margin-top: 15px;">
            <div class="progress-bar">
              <div class="progress-fill green" style="width: {child_rate}%"></div>
            </div>
            <p style="text-align: center; margin-top: 8px; color: #666;">
              掌握率: {child_rate:.1f}%
            </p>
          </div>
        </div>'''
        
        # 知识点薄弱项
        kp_list = ""
        for i, kp in enumerate(stats['by_knowledge_point'][:5]):
            count = kp['count']
            level = 'kp-count' if count >= 3 else 'kp-count medium' if count >= 2 else 'kp-count low'
            kp_list += f'''
          <div class="kp-item">
            <span class="kp-name">{kp['name'] or '未分类'}</span>
            <span class="{level}">{count}题</span>
          </div>'''
        
        if not kp_list:
            kp_list = '<p style="color: #999; text-align: center;">暂无数据</p>'
        
        # 最近错题
        recent_list = ""
        for item in recent[:5]:
            status_class = item.get('status', 'new')
            status_text = {'new': '待学习', 'learning': '学习中', 'mastered': '已掌握'}.get(status_class, status_class)
            content = item.get('problem_content', '')[:50]
            if len(item.get('problem_content', '')) > 50:
                content += '...'
            
            recent_list += f'''
          <li class="recent-item">
            <div class="title">{content}</div>
            <div class="meta">
              {item.get('child_name', '')} · {item.get('kp_name', '未分类')} 
              <span class="badge {status_class}">{status_text}</span>
            </div>
          </li>'''
        
        if not recent_list:
            recent_list = '<li class="recent-item"><div class="title">暂无错题记录</div></li>'
        
        # 状态饼图
        pie_data = {
            'new': new_count,
            'learning': learning_count,
            'mastered': mastered_count
        }
        pie_chart = self._generate_pie_chart_html(pie_data)
        
        # 标题
        title = "数学学习进度看板"
        if child_id:
            child = next((c for c in children if c['id'] == child_id), None)
            if child:
                title = f"{child['avatar']} {child['name']}的学习看板"
        
        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  {DASHBOARD_STYLE}
</head>
<body>
  <div class="dashboard">
    <div class="header">
      <h1>📊 {title}</h1>
      <p class="date">{datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
    </div>
    
    <div class="grid">
      <!-- 总体统计 -->
      <div class="card">
        <h2><span class="icon">📈</span> 总体统计</h2>
        
        <div class="stat-row">
          <span class="stat-label">错题总数</span>
          <span class="stat-value">{total}</span>
        </div>
        <div class="stat-row">
          <span class="stat-label">待学习</span>
          <span class="stat-value new">{new_count}</span>
        </div>
        <div class="stat-row">
          <span class="stat-label">学习中</span>
          <span class="stat-value learning">{learning_count}</span>
        </div>
        <div class="stat-row">
          <span class="stat-label">已掌握</span>
          <span class="stat-value mastered">{mastered_count}</span>
        </div>
      </div>
      
      <!-- 掌握进度 -->
      <div class="card">
        <h2><span class="icon">🎯</span> 掌握进度</h2>
        
        <div class="chart-container">
          {pie_chart}
        </div>
        
        <div style="margin-top: 15px;">
          <div class="progress-bar">
            <div class="progress-fill green" style="width: {mastery_rate}%"></div>
          </div>
          <p style="text-align: center; margin-top: 8px; color: #666;">
            总掌握率: {mastery_rate:.1f}%
          </p>
        </div>
      </div>
      
      {children_cards}
      
      <!-- 薄弱知识点 -->
      <div class="card">
        <h2><span class="icon">🔍</span> 知识薄弱点 TOP 5</h2>
        {kp_list}
      </div>
      
      <!-- 最近错题 -->
      <div class="card">
        <h2><span class="icon">📝</span> 最近错题</h2>
        <ul class="recent-list">
          {recent_list}
        </ul>
      </div>
    </div>
    
    <div class="footer">
      <p>💫 小学数学错题追踪系统 · 会画图就会解题</p>
    </div>
  </div>
</body>
</html>'''
        return html
    
    def _generate_pie_chart_html(self, data: Dict[str, int]) -> str:
        """生成CSS饼图"""
        total = sum(data.values())
        if total == 0:
            return '<div style="text-align: center; color: #999;">暂无数据</div>'
        
        # 计算角度
        colors = {
            'new': '#e74c3c',
            'learning': '#f39c12',
            'mastered': '#27ae60'
        }
        
        # 使用conic-gradient
        gradient_parts = []
        current_angle = 0
        
        for key, value in data.items():
            if value == 0:
                continue
            percentage = value / total * 100
            end_angle = current_angle + percentage
            color = colors.get(key, '#999')
            gradient_parts.append(f"{color} {current_angle}% {end_angle}%")
            current_angle = end_angle
        
        gradient = ', '.join(gradient_parts)
        
        legend = ""
        labels = {'new': '待学习', 'learning': '学习中', 'mastered': '已掌握'}
        for key, value in data.items():
            if value > 0:
                legend += f'''
            <div class="legend-item">
              <div class="legend-color" style="background: {colors[key]}"></div>
              <span>{labels[key]}: {value}</span>
            </div>'''
        
        return f'''
        <div class="pie-chart" style="background: conic-gradient({gradient});"></div>
        <div class="legend">
          {legend}
        </div>'''


def update_all_dashboards():
    """更新所有看板"""
    generator = DashboardGenerator()
    
    # 生成汇总看板
    generator.generate_dashboard()
    
    # 生成每个孩子的看板
    for child in get_children():
        generator.generate_dashboard(child['id'])
    
    print("[OK] All dashboards updated")


if __name__ == "__main__":
    update_all_dashboards()
