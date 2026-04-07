# 📚 小学数学错题追踪系统

> **核心理念**：会画图就会解题 —— 约 70% 的小学数学应用题可以通过画图变得更容易理解

## 🎯 功能概述

1. **作业照片识别** → 自动识别题目、判断对错
2. **错题录入归档** → SQLite数据库持久化存储
3. **可视化讲解** → SVG动画教学页面，铅笔风格
4. **进度看板** → HTML看板展示错题分布、知识薄弱点

## 👤 用户画像

- 家长（非教师）
- 两个2018年出生的孩子（大宝、二宝）
- 当前年级：二年级

## 📁 目录结构

```
math-tracker/
├── SCHEMA.sql              # 数据库结构
├── SEED_DATA.sql           # 初始数据
├── math_tracker.py         # 核心数据库模块
├── lesson_generator.py     # 讲解页面生成器
├── dashboard_generator.py  # 看板生成器
├── homework_processor.py   # 作业处理主流程
├── data/
│   ├── math_tracker.db     # SQLite数据库
│   └── photos/             # 作业照片存储
├── output/
│   ├── lessons/            # 生成的讲解页面
│   └── dashboard/          # 进度看板
└── README.md
```

## 🚀 快速开始

### 1. 初始化系统

```python
from math_tracker import init_db
init_db()  # 创建数据库和初始数据
```

或运行：
```bash
python math_tracker.py
```

### 2. 处理作业照片

当小梦（AI助手）收到作业照片时，会：

1. **分析照片** → 识别每道题目的内容和孩子答案
2. **判断对错** → 对比正确答案
3. **录入错题** → 自动匹配知识点，存储到数据库
4. **生成讲解** → 为每道错题制作SVG动画教学页面
5. **更新看板** → 刷新进度统计

### 3. 查看结果

- **看板**：`output/dashboard/dashboard_all.html`（汇总）或 `dashboard_child_1.html`（大宝） / `dashboard_child_2.html`（二宝）
- **讲解**：`output/lessons/lesson_YYYYMMDD_HHMMSS_ID.html`

## 📖 六种核心画图法

| 画图法 | 适用题型 | 说明 |
|--------|----------|------|
| 线段图 | 求总数、求剩余、求相差、倍数、年龄 | 最经典的画图法，用线段长度表示数量关系 |
| 韦恩图 | 分类计数、重叠问题、集合 | 用圆圈表示集合，展示分类和重叠关系 |
| 方块图/阵列图 | 乘法、除法、分组、面积 | 用方块表示单位数量，直观展示乘除法 |
| 树形图 | 分类、植树问题、决策树 | 分支结构展示分类或层级关系 |
| 分组图 | 平均分、除法、分组 | 用方框圈出每组，展示平均分的概念 |
| 表格图 | 时间问题、年龄问题、比较问题 | 用表格整理信息，便于对比和推理 |

## 🎨 讲解页面风格

- **铅笔质感**：模拟手绘风格，亲切自然
- **分波动画**：让孩子看到「图是怎么一步步画出来的」
- **弧线箭头**：标注数量关系和变化方向
- **单色配色**：减少视觉干扰，聚焦数学本质

## 📊 知识点体系

系统预设了二年级核心知识点：

### 数与代数
- 20/100以内加减法
- 表内乘除法
- 混合运算
- 两步计算应用题

### 图形与几何
- 认识图形
- 长度单位
- 角的初步认识

### 统计与概率
- 简单统计
- 数据收集整理

### 经典应用题类型
- 求总数、求剩余、求相差
- 倍数问题、平均分问题
- 植树问题、年龄问题、时间问题

## 🔄 典型交互流程

```
用户发送作业照片
       ↓
小梦分析照片内容
       ↓
识别题目 → 判断对错
       ↓
录入选错题到数据库
       ↓
为每道错题生成讲解
       ↓
更新进度看板
       ↓
返回处理结果给用户
```

## 🛠 API 参考

### 处理作业

```python
from homework_processor import process_from_ai_analysis

result = process_from_ai_analysis(
    photo_path="homework.jpg",
    child_id=1,  # 1=大宝，2=二宝
    ai_analysis={
        "problems": [
            {
                "content": "题目内容...",
                "child_answer": "孩子的答案",
                "correct_answer": "正确答案",
                "is_correct": False,
                "problem_type": "应用题",
                "keywords": ["关键词"]
            }
        ]
    },
    source="数学练习册第10页"
)
```

### 查询错题

```python
from math_tracker import get_wrong_answers, get_wrong_stats

# 获取所有错题
wrong_answers = get_wrong_answers()

# 获取某个孩子的错题
child_wrong = get_wrong_answers(child_id=1)

# 获取统计
stats = get_wrong_stats()
```

### 生成讲解

```python
from lesson_generator import LessonGenerator

generator = LessonGenerator()
lesson_path = generator.generate_lesson(
    problem={'content': '题目内容', 'problem_type': '应用题'},
    knowledge_point={'name': '求总数', 'drawing_methods': ['线段图']}
)
```

## 📝 数据模型

### 孩子档案 (children)
- id, name, birth_year, grade, avatar

### 知识点 (knowledge_points)
- code, name, category, subcategory, grade_level, difficulty, drawing_methods, keywords

### 题目库 (problems)
- content, problem_type, knowledge_point_id, answer, drawing_type, difficulty

### 错题记录 (wrong_answers)
- child_id, problem_id, child_answer, correct_answer, error_type, knowledge_point_id, status, mastery_score, lesson_path

### 复习记录 (review_logs)
- wrong_answer_id, result, time_spent_seconds

## 💡 使用提示

1. **拍照建议**：光线充足，字迹清晰，避免反光
2. **标注来源**：帮助追踪题目来源（练习册、试卷等）
3. **定期复习**：查看看板，针对性讲解薄弱知识点
4. **鼓励画图**：让孩子跟着讲解页面自己画图

## 🎯 未来扩展

- [ ] 支持更多题型（填空题、选择题）
- [ ] 添加语音讲解
- [ ] 生成复习计划
- [ ] 错题打印功能
- [ ] 多设备同步

---

💫 **会画图就会解题** —— 让数学学习更直观、更有趣！
