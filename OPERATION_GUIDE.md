# 小梦操作指南 - 数学错题追踪系统

## 系统概述

这是一个为双胞胎（大宝、二宝，2018年出生）设计的小学数学错题追踪和教学辅助系统。

**核心理念**：会画图就会解题 — 约70%的小学数学应用题可以通过画图变得更容易理解。

## 文件位置

```
C:\Users\41423\.openclaw\workspace\math-tracker\
├── data\math_tracker.db       # 数据库
├── output\
│   ├── dashboard\              # 进度看板
│   │   ├── dashboard_all.html      # 汇总看板
│   │   ├── dashboard_child_1.html  # 大宝看板
│   │   └── dashboard_child_2.html  # 二宝看板
│   └── lessons\                 # 讲解页面（自动生成）
```

## 处理作业照片流程

当MJ老板发来作业照片时，按以下步骤操作：

### 步骤1：分析照片

使用 image 工具分析作业照片，识别：
- 每道题目的内容
- 孩子写的答案
- 判断对错

### 步骤2：整理分析结果

将识别结果整理成以下JSON格式：

```json
{
  "problems": [
    {
      "content": "完整题目内容",
      "child_answer": "孩子写的答案",
      "correct_answer": "正确答案",
      "is_correct": false,
      "problem_type": "应用题",
      "keywords": ["关键词1", "关键词2"]
    }
  ]
}
```

**关键词提示**：
- "一共"、"总共" → 求总数问题
- "还剩"、"剩下" → 求剩余问题
- "比...多"、"比...少" → 求相差问题
- "倍" → 倍数问题
- "平均" → 平均分问题
- "岁"、"年后"、"年前" → 年龄问题

### 步骤3：调用处理函数

```python
from homework_processor import process_from_ai_analysis

result = process_from_ai_analysis(
    photo_path="照片路径（用于归档）",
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
    homework_date="2026-04-07",  # 可选
    source="数学练习册第10页"  # 可选，记录来源
)
```

### 步骤4：汇报结果

处理完成后，向MJ老板报告：
- 本次作业统计：共几题，对几题，错几题
- 错题知识点
- 讲解页面位置
- 看板更新情况

## 快速查询命令

### 查询错题
```python
from math_tracker import get_wrong_answers, get_wrong_stats

# 获取所有错题
all_wrong = get_wrong_answers()

# 获取大宝的错题
dabao_wrong = get_wrong_answers(child_id=1)

# 获取待学习的错题
new_wrong = get_wrong_answers(status='new')

# 获取统计
stats = get_wrong_stats()
```

### 更新看板
```python
from dashboard_generator import update_all_dashboards
update_all_dashboards()
```

## 六种核心画图法

系统自动选择最适合的画图法生成讲解：

| 画图法 | 适用题型 |
|--------|----------|
| 线段图 | 求总数、求剩余、求相差、倍数、年龄 |
| 韦恩图 | 分类计数、重叠问题 |
| 方块图/阵列图 | 乘法、除法、分组 |
| 树形图 | 分类、植树问题 |
| 分组图 | 平均分、除法 |
| 表格图 | 时间问题、年龄问题、比较问题 |

## 注意事项

1. **照片质量**：光线充足，字迹清晰
2. **标注来源**：帮助追踪题目来源（练习册名、页码）
3. **定期复习**：查看知识薄弱点，针对性讲解
4. **鼓励画图**：让孩子跟着讲解页面自己画图

## 知识点体系（预设）

系统已预设22个知识点，涵盖二年级核心内容：

- **数与代数**：加减法、乘除法、混合运算、应用题
- **图形与几何**：认识图形、长度单位、角
- **统计与概率**：简单统计、数据收集
- **经典应用题**：求总数、求剩余、求相差、倍数、平均分、植树、年龄、时间

---

💫 **会画图就会解题** — 让数学学习更直观、更有趣！
