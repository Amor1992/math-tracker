-- 小学数学错题追踪系统 数据库结构
-- 设计目标：追踪双胞胎(2018年出生)的数学学习进度

-- 孩子档案表
CREATE TABLE IF NOT EXISTS children (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    birth_year INTEGER NOT NULL DEFAULT 2018,
    grade INTEGER DEFAULT 2,  -- 当前年级
    avatar TEXT,              -- 头像标识
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- 知识点表（小学数学知识点体系）
CREATE TABLE IF NOT EXISTS knowledge_points (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,     -- 知识点编码，如 "2A-001"
    name TEXT NOT NULL,            -- 知识点名称
    category TEXT NOT NULL,        -- 大类：数与代数/图形与几何/统计与概率
    subcategory TEXT,              -- 子类
    grade_level INTEGER,           -- 适用年级
    difficulty INTEGER DEFAULT 1,  -- 难度 1-5
    drawing_methods TEXT,          -- 推荐画图法（JSON数组）
    description TEXT,
    keywords TEXT                  -- 关键词，用于自动分类
);

-- 题目库表
CREATE TABLE IF NOT EXISTS problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id TEXT UNIQUE,       -- 外部标识（如练习册编号）
    content TEXT NOT NULL,         -- 题目内容
    problem_type TEXT,             -- 题型：应用题/计算题/填空题/选择题
    knowledge_point_id INTEGER,
    answer TEXT,                   -- 标准答案
    solution_steps TEXT,           -- 解题步骤（JSON）
    drawing_type TEXT,             -- 推荐画图类型
    difficulty INTEGER DEFAULT 1,
    source TEXT,                   -- 来源：练习册/试卷/作业
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (knowledge_point_id) REFERENCES knowledge_points(id)
);

-- 作业批次表（每次拍照上传为一个批次）
CREATE TABLE IF NOT EXISTS homework_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    child_id INTEGER NOT NULL,
    photo_path TEXT,               -- 原始照片路径
    photo_date DATE,               -- 作业日期
    subject TEXT DEFAULT '数学',
    source TEXT,                   -- 来源描述
    total_problems INTEGER DEFAULT 0,
    correct_count INTEGER DEFAULT 0,
    wrong_count INTEGER DEFAULT 0,
    processed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (child_id) REFERENCES children(id)
);

-- 错题记录表（核心表）
CREATE TABLE IF NOT EXISTS wrong_answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    child_id INTEGER NOT NULL,
    problem_id INTEGER,            -- 关联题目库（可为空，新题先录入）
    batch_id INTEGER,              -- 关联作业批次
    child_answer TEXT,             -- 孩子的答案
    correct_answer TEXT,           -- 正确答案
    error_type TEXT,               -- 错误类型：计算错误/理解错误/粗心/概念不清
    knowledge_point_id INTEGER,
    status TEXT DEFAULT 'new',     -- 状态：new/learning/mastered/abandoned
    mastery_score INTEGER DEFAULT 0, -- 掌握程度 0-100
    review_count INTEGER DEFAULT 0, -- 复习次数
    last_review_at DATETIME,
    lesson_path TEXT,              -- 生成的讲解页面路径
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (child_id) REFERENCES children(id),
    FOREIGN KEY (problem_id) REFERENCES problems(id),
    FOREIGN KEY (batch_id) REFERENCES homework_batches(id),
    FOREIGN KEY (knowledge_point_id) REFERENCES knowledge_points(id)
);

-- 复习记录表
CREATE TABLE IF NOT EXISTS review_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wrong_answer_id INTEGER NOT NULL,
    reviewed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    result TEXT,                   -- correct/wrong/partial
    child_response TEXT,           -- 孩子的回答
    time_spent_seconds INTEGER,
    notes TEXT,
    FOREIGN KEY (wrong_answer_id) REFERENCES wrong_answers(id)
);

-- 讲解模板表（6种画图法的模板）
CREATE TABLE IF NOT EXISTS lesson_templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    drawing_method TEXT NOT NULL,  -- 画图法名称
    svg_template TEXT NOT NULL,    -- SVG模板
    animation_config TEXT,         -- 动画配置（JSON）
    applicable_types TEXT,         -- 适用的题型
    description TEXT
);

-- 索引
CREATE INDEX IF NOT EXISTS idx_wrong_child ON wrong_answers(child_id);
CREATE INDEX IF NOT EXISTS idx_wrong_status ON wrong_answers(status);
CREATE INDEX IF NOT EXISTS idx_wrong_kp ON wrong_answers(knowledge_point_id);
CREATE INDEX IF NOT EXISTS idx_kp_category ON knowledge_points(category);
CREATE INDEX IF NOT EXISTS idx_kp_grade ON knowledge_points(grade_level);
