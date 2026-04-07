#!/usr/bin/env python3
"""
小学数学讲解生成器
生成铅笔风格的SVG动画讲解页面
核心画图法：线段图、韦恩图、方块图/阵列图、树形图、分组图、表格图
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

BASE_DIR = Path(__file__).parent.absolute()
LESSONS_DIR = BASE_DIR / "output" / "lessons"
TEMPLATES_DIR = BASE_DIR / "templates"

# 铅笔风格CSS
PENCIL_STYLE = """
<style>
.pencil-style {
    filter: url(#pencilTexture);
}
.lesson-container {
    font-family: 'Comic Sans MS', 'Ma Shan Zheng', cursive;
    max-width: 800px;
    margin: 0 auto;
    padding: 20px;
    background: #fefcf3;
    min-height: 100vh;
}
.problem-box {
    background: #fff9e6;
    border: 2px dashed #c9a227;
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 20px;
}
.step-box {
    background: #f5f5dc;
    border-left: 4px solid #8b7355;
    padding: 15px;
    margin: 15px 0;
    animation: fadeIn 0.5s ease-in;
}
.svg-container {
    background: #fff;
    border: 1px solid #ddd;
    border-radius: 8px;
    padding: 10px;
    margin: 10px 0;
    overflow: hidden;
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
}
@keyframes drawLine {
    from { stroke-dashoffset: 1000; }
    to { stroke-dashoffset: 0; }
}
@keyframes writeText {
    from { opacity: 0; }
    to { opacity: 1; }
}
.draw-animation {
    stroke-dasharray: 1000;
    animation: drawLine 2s ease-in-out forwards;
}
.text-animation {
    opacity: 0;
    animation: writeText 0.5s ease-in forwards;
}
.arc-animation {
    animation: drawLine 1.5s ease-in-out forwards;
}
</style>
"""

# SVG滤镜定义（铅笔质感）
SVG_FILTERS = """
<svg width="0" height="0">
  <defs>
    <filter id="pencilTexture" x="-10%" y="-10%" width="120%" height="120%">
      <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="5" result="noise"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="1" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
    <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto">
      <path d="M0,0 L0,6 L9,3 z" fill="#555" class="pencil-style"/>
    </marker>
    <marker id="arrow-arc" markerWidth="8" markerHeight="8" refX="7" refY="3" orient="auto">
      <path d="M0,0 L0,6 L7,3 z" fill="#e74c3c" class="pencil-style"/>
    </marker>
  </defs>
</svg>
"""

class LessonGenerator:
    """讲解页面生成器"""
    
    def __init__(self):
        LESSONS_DIR.mkdir(parents=True, exist_ok=True)
        self.drawing_methods = {
            '线段图': self._draw_line_segment,
            '韦恩图': self._draw_venn,
            '方块图': self._draw_blocks,
            '阵列图': self._draw_array,
            '树形图': self._draw_tree,
            '分组图': self._draw_groups,
            '表格图': self._draw_table,
            '对比图': self._draw_comparison,
            '时间轴图': self._draw_timeline,
        }
    
    def generate_lesson(self, problem: Dict, knowledge_point: Dict = None) -> str:
        """
        生成完整的讲解页面
        返回生成的文件路径
        """
        problem_content = problem.get('content', '')
        problem_type = problem.get('problem_type', '应用题')
        drawing_type = problem.get('drawing_type') or (knowledge_point.get('drawing_methods', ['线段图'])[0] if knowledge_point else '线段图')
        
        # 分析题目提取关键数据
        data = self._parse_problem(problem_content)
        
        # 生成SVG讲解步骤
        steps = self._generate_steps(data, drawing_type)
        
        # 生成HTML页面
        html = self._build_html(problem, knowledge_point, steps, data)
        
        # 保存文件
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"lesson_{timestamp}_{problem.get('id', 'new')}.html"
        filepath = LESSONS_DIR / filename
        
        filepath.write_text(html, encoding='utf-8')
        return str(filepath)
    
    def _parse_problem(self, content: str) -> Dict:
        """
        解析题目内容，提取数字和关系
        这是简化版本，实际应用中可以用更复杂的NLP
        """
        import re
        
        # 提取所有数字
        numbers = [int(n) for n in re.findall(r'\b(\d+)\b', content)]
        
        # 识别题型关键词
        problem_type = 'unknown'
        if any(kw in content for kw in ['一共', '总共', '合计']):
            problem_type = '求总数'
        elif any(kw in content for kw in ['还剩', '剩下', '还有']):
            problem_type = '求剩余'
        elif any(kw in content for kw in ['比...多', '比...少', '多多少', '少多少']):
            problem_type = '求相差'
        elif any(kw in content for kw in ['倍', '是...的']):
            problem_type = '倍数问题'
        elif any(kw in content for kw in ['平均', '每份']):
            problem_type = '平均分'
        elif any(kw in content for kw in ['岁', '年后', '年前']):
            problem_type = '年龄问题'
        elif any(kw in content for kw in ['时', '分', '经过']):
            problem_type = '时间问题'
        
        # 确保至少有默认数字（用于演示）
        if len(numbers) < 2:
            numbers = [5, 3]  # 默认示例数字
        
        return {
            'content': content,
            'numbers': numbers,
            'problem_type': problem_type,
            'operands': numbers[:3]  # 取前几个数字作为操作数
        }
    
    def _generate_steps(self, data: Dict, drawing_type: str) -> List[Dict]:
        """生成讲解步骤"""
        steps = []
        problem_type = data['problem_type']
        numbers = data['operands']
        
        # 步骤1：读题理解
        steps.append({
            'title': '第一步：读题目',
            'content': '让我们先读懂题目在说什么...',
            'svg': self._svg_read_problem(data),
            'explanation': self._explain_read(data)
        })
        
        # 步骤2：画图分析
        draw_func = self.drawing_methods.get(drawing_type, self._draw_line_segment)
        steps.append({
            'title': f'第二步：画{drawing_type}',
            'content': '画图是最关键的一步！会画图就会解题~',
            'svg': draw_func(data),
            'explanation': '看！我们把题目变成了一目了然的图。'
        })
        
        # 步骤3：列式计算
        steps.append({
            'title': '第三步：列算式',
            'content': '现在根据图来列算式：',
            'svg': self._svg_formula(data),
            'explanation': self._explain_formula(data)
        })
        
        # 步骤4：得出答案
        steps.append({
            'title': '第四步：写答案',
            'content': '',
            'svg': self._svg_answer(data),
            'explanation': '答对了！记得写上单位哦~'
        })
        
        return steps
    
    # ========== SVG绘图方法 ==========
    
    def _svg_read_problem(self, data: Dict) -> str:
        """读题步骤的SVG - 标注关键信息"""
        content = data['content']
        # 简化版本：显示题目并高亮数字
        numbers = data['numbers']
        
        svg = f'''<svg viewBox="0 0 400 80" class="pencil-style">
  <rect x="5" y="5" width="390" height="70" fill="#fff9e6" stroke="#c9a227" stroke-width="2" rx="8"/>
  <text x="20" y="40" font-size="14" fill="#333">
    <tspan>📝 {content[:30]}...</tspan>
  </text>
  <text x="20" y="60" font-size="12" fill="#e74c3c">
    <tspan class="text-animation" style="animation-delay: 0.5s">🔑 关键数字: {", ".join(map(str, numbers[:3]))}</tspan>
  </text>
</svg>'''
        return svg
    
    def _draw_line_segment(self, data: Dict) -> str:
        """线段图 - 最经典的画图法"""
        numbers = data['operands']
        if len(numbers) < 2:
            numbers = [3, 5]  # 示例数据
        
        a, b = numbers[0], numbers[1]
        total = a + b
        
        # 计算线段长度（按比例缩放）
        scale = min(300 / max(a, b, total), 40)
        len_a = a * scale
        len_b = b * scale
        len_total = total * scale
        
        svg = f'''<svg viewBox="0 0 450 180" class="pencil-style">
  {SVG_FILTERS.split('</defs>')[0].split('<defs>')[1]}
  
  <!-- 第一条线段 - 已知量A -->
  <g transform="translate(30, 40)">
    <line x1="0" y1="0" x2="{len_a}" y2="0" stroke="#3498db" stroke-width="3" class="draw-animation" style="animation-delay: 0s"/>
    <line x1="0" y1="-5" x2="0" y2="5" stroke="#3498db" stroke-width="2"/>
    <line x1="{len_a}" y1="-5" x2="{len_a}" y2="5" stroke="#3498db" stroke-width="2"/>
    <text x="{len_a/2}" y="25" text-anchor="middle" font-size="14" fill="#3498db" class="text-animation" style="animation-delay: 1s">{a}</text>
    <text x="-10" y="5" text-anchor="end" font-size="12" fill="#666">A:</text>
  </g>
  
  <!-- 第二条线段 - 已知量B -->
  <g transform="translate(30, 100)">
    <line x1="0" y1="0" x2="{len_b}" y2="0" stroke="#e74c3c" stroke-width="3" class="draw-animation" style="animation-delay: 0.5s"/>
    <line x1="0" y1="-5" x2="0" y2="5" stroke="#e74c3c" stroke-width="2"/>
    <line x1="{len_b}" y1="-5" x2="{len_b}" y2="5" stroke="#e74c3c" stroke-width="2"/>
    <text x="{len_b/2}" y="25" text-anchor="middle" font-size="14" fill="#e74c3c" class="text-animation" style="animation-delay: 1.5s">{b}</text>
    <text x="-10" y="5" text-anchor="end" font-size="12" fill="#666">B:</text>
  </g>
  
  <!-- 弧线箭头表示关系 -->
  <path d="M {30 + len_a + 10} 40 Q {30 + len_a + 30} 70 {30 + len_b + 10} 100" 
        fill="none" stroke="#27ae60" stroke-width="2" stroke-dasharray="5,3"
        class="arc-animation" style="animation-delay: 2s" marker-end="url(#arrow-arc)"/>
  
  <!-- 汇总线段 -->
  <g transform="translate(30, 150)">
    <line x1="0" y1="0" x2="{len_total}" y2="0" stroke="#9b59b6" stroke-width="3" class="draw-animation" style="animation-delay: 2.5s"/>
    <text x="{len_total/2}" y="-10" text-anchor="middle" font-size="14" fill="#9b59b6" class="text-animation" style="animation-delay: 3s">一共: ?</text>
  </g>
  
  <!-- 动画标签 -->
  <text x="400" y="20" font-size="10" fill="#999">🎬 画图中...</text>
</svg>'''
        return svg
    
    def _draw_venn(self, data: Dict) -> str:
        """韦恩图 - 用于分类和重叠问题"""
        numbers = data['operands']
        if len(numbers) < 2:
            numbers = [12, 8, 5]  # 示例：A类12个，B类8个，重叠5个
        
        a_only = numbers[0] - (numbers[2] if len(numbers) > 2 else 0)
        b_only = numbers[1] - (numbers[2] if len(numbers) > 2 else 0)
        overlap = numbers[2] if len(numbers) > 2 else 0
        
        svg = f'''<svg viewBox="0 0 400 200" class="pencil-style">
  {SVG_FILTERS.split('</defs>')[0].split('<defs>')[1]}
  
  <!-- 圆A -->
  <circle cx="140" cy="100" r="70" fill="rgba(52,152,219,0.2)" stroke="#3498db" stroke-width="3" stroke-dasharray="5,3" class="draw-animation"/>
  <text x="100" y="100" text-anchor="middle" font-size="16" fill="#3498db" class="text-animation" style="animation-delay: 1s">{a_only}</text>
  <text x="140" y="180" text-anchor="middle" font-size="12" fill="#3498db">集合A</text>
  
  <!-- 圆B -->
  <circle cx="260" cy="100" r="70" fill="rgba(231,76,60,0.2)" stroke="#e74c3c" stroke-width="3" stroke-dasharray="5,3" class="draw-animation" style="animation-delay: 0.5s"/>
  <text x="300" y="100" text-anchor="middle" font-size="16" fill="#e74c3c" class="text-animation" style="animation-delay: 1.5s">{b_only}</text>
  <text x="260" y="180" text-anchor="middle" font-size="12" fill="#e74c3c">集合B</text>
  
  <!-- 重叠部分 -->
  <text x="200" y="100" text-anchor="middle" font-size="16" fill="#9b59b6" class="text-animation" style="animation-delay: 2s">{overlap}</text>
  <text x="200" y="120" text-anchor="middle" font-size="10" fill="#9b59b6">重叠</text>
  
  <!-- 问号标注 -->
  <text x="200" y="30" text-anchor="middle" font-size="20" fill="#27ae60" class="text-animation" style="animation-delay: 2.5s">总数 = ?</text>
</svg>'''
        return svg
    
    def _draw_blocks(self, data: Dict) -> str:
        """方块图 - 用于乘除法"""
        numbers = data['operands']
        if len(numbers) < 2:
            numbers = [3, 4]  # 示例：3组，每组4个
        
        rows = min(numbers[0], 5)  # 最多显示5行
        cols = min(numbers[1] if len(numbers) > 1 else 4, 5)
        
        blocks = ""
        for i in range(rows):
            for j in range(cols):
                delay = (i * cols + j) * 0.1
                x = 50 + j * 35
                y = 40 + i * 35
                blocks += f'''
    <rect x="{x}" y="{y}" width="30" height="30" fill="none" stroke="#3498db" stroke-width="2" rx="3" class="draw-animation" style="animation-delay: {delay}s"/>'''
        
        svg = f'''<svg viewBox="0 0 400 220" class="pencil-style">
  {SVG_FILTERS.split('</defs>')[0].split('<defs>')[1]}
  
  <!-- 标题 -->
  <text x="200" y="25" text-anchor="middle" font-size="14" fill="#666">
    {numbers[0]} 行 × {numbers[1] if len(numbers) > 1 else 4} 列 = ?
  </text>
  
  <!-- 方块阵列 -->
  <g transform="translate(0, 0)">
    {blocks}
  </g>
  
  <!-- 分组框 -->
  <rect x="45" y="35" width="{cols * 35 + 5}" height="{rows * 35 + 5}" 
        fill="none" stroke="#e74c3c" stroke-width="2" stroke-dasharray="10,5" rx="5"
        class="draw-animation" style="animation-delay: 1.5s"/>
  
  <!-- 说明文字 -->
  <text x="200" y="200" text-anchor="middle" font-size="14" fill="#27ae60" class="text-animation" style="animation-delay: 2s">
    一共 {rows}×{cols} = {rows * cols} 个方块
  </text>
</svg>'''
        return svg
    
    def _draw_array(self, data: Dict) -> str:
        """阵列图 - 同方块图，用于乘法"""
        return self._draw_blocks(data)
    
    def _draw_tree(self, data: Dict) -> str:
        """树形图 - 用于分类和层级"""
        svg = '''<svg viewBox="0 0 400 200" class="pencil-style">
  <defs>
    <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto">
      <path d="M0,0 L0,6 L9,3 z" fill="#555"/>
    </marker>
  </defs>
  
  <!-- 根节点 -->
  <circle cx="200" cy="30" r="20" fill="#fff9e6" stroke="#3498db" stroke-width="2" class="draw-animation"/>
  <text x="200" y="35" text-anchor="middle" font-size="12" fill="#3498db">总数</text>
  
  <!-- 分支线 -->
  <line x1="180" y1="50" x2="100" y2="100" stroke="#555" stroke-width="2" class="draw-animation" style="animation-delay: 0.5s"/>
  <line x1="200" y1="50" x2="200" y2="100" stroke="#555" stroke-width="2" class="draw-animation" style="animation-delay: 0.7s"/>
  <line x1="220" y1="50" x2="300" y2="100" stroke="#555" stroke-width="2" class="draw-animation" style="animation-delay: 0.9s"/>
  
  <!-- 子节点 -->
  <circle cx="100" cy="120" r="18" fill="#fff9e6" stroke="#e74c3c" stroke-width="2" class="draw-animation" style="animation-delay: 1s"/>
  <text x="100" y="125" text-anchor="middle" font-size="11" fill="#e74c3c">类别1</text>
  
  <circle cx="200" cy="120" r="18" fill="#fff9e6" stroke="#27ae60" stroke-width="2" class="draw-animation" style="animation-delay: 1.2s"/>
  <text x="200" y="125" text-anchor="middle" font-size="11" fill="#27ae60">类别2</text>
  
  <circle cx="300" cy="120" r="18" fill="#fff9e6" stroke="#9b59b6" stroke-width="2" class="draw-animation" style="animation-delay: 1.4s"/>
  <text x="300" y="125" text-anchor="middle" font-size="11" fill="#9b59b6">类别3</text>
  
  <!-- 数量 -->
  <text x="100" y="160" text-anchor="middle" font-size="14" fill="#555" class="text-animation" style="animation-delay: 1.5s">? 个</text>
  <text x="200" y="160" text-anchor="middle" font-size="14" fill="#555" class="text-animation" style="animation-delay: 1.6s">? 个</text>
  <text x="300" y="160" text-anchor="middle" font-size="14" fill="#555" class="text-animation" style="animation-delay: 1.7s">? 个</text>
</svg>'''
        return svg
    
    def _draw_groups(self, data: Dict) -> str:
        """分组图 - 用于平均分和除法"""
        numbers = data['operands']
        total = numbers[0] if numbers else 12
        groups = numbers[1] if len(numbers) > 1 else 3
        per_group = total // groups
        
        groups_svg = ""
        for i in range(min(groups, 4)):
            x_start = 30 + i * 90
            # 组框
            groups_svg += f'''
    <rect x="{x_start}" y="50" width="70" height="60" fill="none" stroke="#3498db" stroke-width="2" stroke-dasharray="5,3" rx="5" class="draw-animation" style="animation-delay: {i * 0.3}s"/>'''
            # 组内圆点
            for j in range(min(per_group, 4)):
                cx = x_start + 15 + (j % 4) * 15
                cy = 70 + (j // 4) * 20
                groups_svg += f'''
    <circle cx="{cx}" cy="{cy}" r="6" fill="#e74c3c" class="draw-animation" style="animation-delay: {i * 0.3 + 0.2 + j * 0.1}s"/>'''
        
        svg = f'''<svg viewBox="0 0 400 150" class="pencil-style">
  <text x="200" y="25" text-anchor="middle" font-size="14" fill="#666">
    把 {total} 个东西平均分成 {groups} 组
  </text>
  
  {groups_svg}
  
  <text x="200" y="130" text-anchor="middle" font-size="14" fill="#27ae60" class="text-animation" style="animation-delay: 1.5s">
    每组 {per_group} 个
  </text>
</svg>'''
        return svg
    
    def _draw_table(self, data: Dict) -> str:
        """表格图 - 用于对比和推理"""
        svg = '''<svg viewBox="0 0 400 150" class="pencil-style">
  <!-- 表格框架 -->
  <g stroke="#555" stroke-width="2">
    <rect x="50" y="30" width="300" height="100" fill="none" class="draw-animation"/>
    <line x1="150" y1="30" x2="150" y2="130" class="draw-animation" style="animation-delay: 0.3s"/>
    <line x1="250" y1="30" x2="250" y2="130" class="draw-animation" style="animation-delay: 0.4s"/>
    <line x1="50" y1="60" x2="350" y2="60" class="draw-animation" style="animation-delay: 0.5s"/>
    <line x1="50" y1="95" x2="350" y2="95" class="draw-animation" style="animation-delay: 0.6s"/>
  </g>
  
  <!-- 表头 -->
  <text x="100" y="50" text-anchor="middle" font-size="12" fill="#3498db" class="text-animation" style="animation-delay: 0.7s">项目</text>
  <text x="200" y="50" text-anchor="middle" font-size="12" fill="#3498db" class="text-animation" style="animation-delay: 0.8s">数量A</text>
  <text x="300" y="50" text-anchor="middle" font-size="12" fill="#3498db" class="text-animation" style="animation-delay: 0.9s">数量B</text>
  
  <!-- 数据行 -->
  <text x="100" y="80" text-anchor="middle" font-size="11" fill="#555" class="text-animation" style="animation-delay: 1s">第一行</text>
  <text x="200" y="80" text-anchor="middle" font-size="11" fill="#555" class="text-animation" style="animation-delay: 1.1s">?</text>
  <text x="300" y="80" text-anchor="middle" font-size="11" fill="#555" class="text-animation" style="animation-delay: 1.2s">?</text>
  
  <text x="100" y="115" text-anchor="middle" font-size="11" fill="#555" class="text-animation" style="animation-delay: 1.3s">第二行</text>
  <text x="200" y="115" text-anchor="middle" font-size="11" fill="#555" class="text-animation" style="animation-delay: 1.4s">?</text>
  <text x="300" y="115" text-anchor="middle" font-size="11" fill="#555" class="text-animation" style="animation-delay: 1.5s">?</text>
</svg>'''
        return svg
    
    def _draw_comparison(self, data: Dict) -> str:
        """对比图 - 用于比较问题"""
        return self._draw_line_segment(data)  # 复用线段图
    
    def _draw_timeline(self, data: Dict) -> str:
        """时间轴图 - 用于时间问题"""
        svg = '''<svg viewBox="0 0 400 120" class="pencil-style">
  <defs>
    <marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="3" orient="auto">
      <path d="M0,0 L0,6 L9,3 z" fill="#555"/>
    </marker>
  </defs>
  
  <!-- 时间轴 -->
  <line x1="30" y1="60" x2="370" y2="60" stroke="#555" stroke-width="3" marker-end="url(#arrow)" class="draw-animation"/>
  
  <!-- 时间点 -->
  <circle cx="80" cy="60" r="8" fill="#3498db" class="draw-animation" style="animation-delay: 0.5s"/>
  <text x="80" y="90" text-anchor="middle" font-size="11" fill="#3498db" class="text-animation" style="animation-delay: 0.7s">开始</text>
  <text x="80" y="45" text-anchor="middle" font-size="12" fill="#3498db" class="text-animation" style="animation-delay: 0.8s">8:00</text>
  
  <circle cx="200" cy="60" r="8" fill="#e74c3c" class="draw-animation" style="animation-delay: 1s"/>
  <text x="200" y="90" text-anchor="middle" font-size="11" fill="#e74c3c" class="text-animation" style="animation-delay: 1.2s">现在</text>
  <text x="200" y="45" text-anchor="middle" font-size="12" fill="#e74c3c" class="text-animation" style="animation-delay: 1.3s">?</text>
  
  <circle cx="320" cy="60" r="8" fill="#27ae60" class="draw-animation" style="animation-delay: 1.5s"/>
  <text x="320" y="90" text-anchor="middle" font-size="11" fill="#27ae60" class="text-animation" style="animation-delay: 1.7s">结束</text>
  <text x="320" y="45" text-anchor="middle" font-size="12" fill="#27ae60" class="text-animation" style="animation-delay: 1.8s">10:00</text>
  
  <!-- 经过时间 -->
  <path d="M 80 40 Q 140 20 200 40" fill="none" stroke="#9b59b6" stroke-width="2" stroke-dasharray="5,3" class="arc-animation" style="animation-delay: 2s"/>
  <text x="140" y="25" text-anchor="middle" font-size="10" fill="#9b59b6" class="text-animation" style="animation-delay: 2.2s">经过 ? 小时</text>
</svg>'''
        return svg
    
    def _svg_formula(self, data: Dict) -> str:
        """算式SVG"""
        numbers = data['operands']
        if len(numbers) < 2:
            numbers = [3, 5]
        
        problem_type = data['problem_type']
        
        # 根据题型确定运算符
        if problem_type in ['求总数', '倍数问题']:
            op, result = '+', numbers[0] + numbers[1]
            formula = f"{numbers[0]} + {numbers[1]} = {result}"
        elif problem_type in ['求剩余', '求相差']:
            op, result = '-', abs(numbers[0] - numbers[1]) if len(numbers) >= 2 else 0
            formula = f"{max(numbers[:2])} - {min(numbers[:2])} = {result}"
        elif problem_type in ['平均分']:
            op, result = '÷', numbers[0] // numbers[1] if len(numbers) > 1 and numbers[1] != 0 else 0
            formula = f"{numbers[0]} ÷ {numbers[1]} = {result}"
        else:
            op, result = '+', numbers[0] + numbers[1] if len(numbers) >= 2 else numbers[0]
            formula = f"{numbers[0]} + {numbers[1]} = {result}"
        
        svg = f'''<svg viewBox="0 0 300 80" class="pencil-style">
  <rect x="20" y="15" width="260" height="50" fill="#f5f5dc" stroke="#8b7355" stroke-width="2" rx="8"/>
  <text x="150" y="50" text-anchor="middle" font-size="24" fill="#333" font-weight="bold" class="text-animation">
    {formula}
  </text>
</svg>'''
        return svg
    
    def _svg_answer(self, data: Dict) -> str:
        """答案SVG"""
        numbers = data['operands']
        problem_type = data['problem_type']
        
        # 计算答案
        if problem_type in ['求总数']:
            answer = sum(numbers[:2])
        elif problem_type in ['求剩余', '求相差']:
            answer = abs(numbers[0] - numbers[1]) if len(numbers) >= 2 else 0
        else:
            answer = numbers[0] + numbers[1] if len(numbers) >= 2 else numbers[0]
        
        svg = f'''<svg viewBox="0 0 300 60" class="pencil-style">
  <rect x="20" y="5" width="260" height="50" fill="#e8f5e9" stroke="#27ae60" stroke-width="3" rx="10"/>
  <text x="150" y="40" text-anchor="middle" font-size="20" fill="#27ae60" font-weight="bold">
    ✓ 答：{answer}
  </text>
</svg>'''
        return svg
    
    # ========== 文字说明 ==========
    
    def _explain_read(self, data: Dict) -> str:
        return f"题目里有这些数字：{', '.join(map(str, data['numbers'][:3]))}。让我们看看它们之间的关系。"
    
    def _explain_formula(self, data: Dict) -> str:
        problem_type = data['problem_type']
        explanations = {
            '求总数': "求一共多少，用加法：把两部分加起来。",
            '求剩余': "求还剩多少，用减法：从总数里减去用掉的。",
            '求相差': "求相差多少，用减法：大数减去小数。",
            '倍数问题': "求倍数，用乘法或除法：看清楚是求几倍还是求一份数。",
            '平均分': "求平均，用除法：总数除以份数。",
            'unknown': "根据题意，选择合适的运算方法。"
        }
        return explanations.get(problem_type, "根据图示，列出算式并计算。")
    
    def _build_html(self, problem: Dict, knowledge_point: Dict, 
                    steps: List[Dict], data: Dict) -> str:
        """构建完整的HTML页面"""
        kp_name = knowledge_point.get('name', '数学题') if knowledge_point else '数学题'
        problem_content = problem.get('content', '')
        
        steps_html = ""
        for i, step in enumerate(steps, 1):
            steps_html += f'''
        <div class="step-box" style="animation-delay: {i * 0.5}s">
          <h3>📌 {step['title']}</h3>
          <p>{step['content']}</p>
          <div class="svg-container">
            {step['svg']}
          </div>
          <p style="color: #666; font-style: italic;">💡 {step['explanation']}</p>
        </div>'''
        
        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>数学讲解 - {kp_name}</title>
  {PENCIL_STYLE}
</head>
<body>
  <div class="lesson-container">
    <h1>📝 数学讲解</h1>
    
    <div class="problem-box">
      <h2>题目</h2>
      <p style="font-size: 18px;">{problem_content}</p>
      <p><strong>知识点：</strong>{kp_name}</p>
    </div>
    
    <h2>🎓 讲解步骤</h2>
    {steps_html}
    
    <div style="margin-top: 30px; padding: 20px; background: #e3f2fd; border-radius: 10px;">
      <h3>🎯 记住</h3>
      <p><strong>会画图就会解题！</strong></p>
      <p>遇到应用题，先画图，再列式，最后写答案。</p>
    </div>
    
    <footer style="margin-top: 40px; text-align: center; color: #999; font-size: 12px;">
      生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')} | 
      小学数学错题追踪系统 💫
    </footer>
  </div>
  
  {SVG_FILTERS}
</body>
</html>'''
        return html


# 便捷函数
def generate_lesson_for_wrong_answer(wrong_answer: Dict) -> str:
    """为错题生成讲解页面"""
    generator = LessonGenerator()
    
    problem = {
        'id': wrong_answer.get('problem_id'),
        'content': wrong_answer.get('problem_content', ''),
        'problem_type': '应用题'
    }
    
    knowledge_point = None
    if wrong_answer.get('kp_code'):
        knowledge_point = {
            'name': wrong_answer.get('kp_name'),
            'code': wrong_answer.get('kp_code'),
            'drawing_methods': ['线段图']
        }
    
    return generator.generate_lesson(problem, knowledge_point)


if __name__ == "__main__":
    # 测试生成
    generator = LessonGenerator()
    
    test_problem = {
        'id': 1,
        'content': '小明有5个苹果，小红比小明多3个苹果，小红有多少个苹果？',
        'problem_type': '应用题'
    }
    
    test_kp = {
        'name': '求相差问题',
        'code': '2W-003',
        'drawing_methods': ['线段图', '对比图']
    }
    
    filepath = generator.generate_lesson(test_problem, test_kp)
    print(f"✅ 讲解页面已生成: {filepath}")
