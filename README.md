# 用户反馈分析系统

## 项目概述

**基于大模型的用户反馈分析在科创企业产品迭代决策中的作用研究**

英文名：Research on the Role of Large Language Model-Based User Feedback Analysis in Product Iteration Decision-Making of Technology Innovation Enterprises

这是一个基于大语言模型的智能用户反馈分析系统，旨在帮助科创企业通过分析用户反馈数据，为产品迭代决策提供科学依据。

## 项目目标

### 目标一（分析层）
构建基于大语言模型的用户声音深度分析引擎，具备处理多渠道、非结构化用户反馈数据的能力，包括：
- 情感分析
- 意图识别
- 主题聚类
- 洞察摘要生成

### 目标二（决策层）
设计系统性框架将分析洞察转化为可量化、可排序的决策输入，为产品经理提供数据驱动的迭代优先级建议。

## 系统架构

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   数据源层      │    │   分析引擎      │    │   决策框架      │    │   输出应用      │
├─────────────────┤    ├─────────────────┤    ├─────────────────┤    ├─────────────────┤
│ App Store评论   │    │ 数据预处理模块  │    │ 洞察量化模块    │    │ BI数据看板      │
│ 客服工单        │ -> │ LLM核心分析模块 │ -> │ 优先级排序模块  │ -> │ 自动生成需求    │
│ 社交媒体        │    │ 洞察存储模块    │    │ 决策支持模块    │    │ 关键问题预警    │
│ 用户调研        │    │                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘    └─────────────────┘
```

## 技术栈

### 后端
- **框架**: FastAPI
- **数据库**: PostgreSQL + SQLAlchemy
- **LLM**: OpenAI GPT-4 + Google Gemini
- **数据处理**: Pandas + NumPy + BeautifulSoup
- **机器学习**: scikit-learn + sentence-transformers + HDBSCAN
- **任务队列**: Celery + Redis

### 前端
- **框架**: Vue 3 + TypeScript
- **UI组件**: Element Plus
- **图表**: ECharts
- **状态管理**: Vuex
- **路由**: Vue Router

## 项目结构

```
FeedbackAnalysisCurosr/
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── api/               # API路由
│   │   ├── core/              # 核心配置
│   │   ├── models/            # 数据模型
│   │   ├── services/          # 业务服务
│   │   │   ├── analysis/      # LLM分析引擎
│   │   │   ├── data_ingestion/# 数据预处理
│   │   │   └── decision/      # 决策引擎
│   │   └── main.py           # 应用入口
│   └── requirements.txt       # Python依赖
├── frontend/                  # 前端代码
│   ├── src/
│   │   ├── components/        # Vue组件
│   │   ├── views/            # 页面组件
│   │   ├── store/            # Vuex状态管理
│   │   ├── router/           # 路由配置
│   │   ├── utils/            # 工具函数
│   │   └── styles/           # 样式文件
│   └── package.json          # 前端依赖
├── Updates.md                # 更新记录
└── README.md                # 项目文档
```

## 安装部署

### 环境要求

- Python 3.8+
- Node.js 16+
- PostgreSQL 12+
- Redis 6+

### 后端部署

1. **克隆项目**
```bash
git clone <repository-url>
cd FeedbackAnalysisCurosr
```

2. **创建虚拟环境**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **配置环境变量**
```bash
# 创建 .env 文件
cp .env.example .env
# 编辑配置项
```

5. **数据库初始化**
```bash
# 创建数据库表
python -c "from app.models.database import create_tables; create_tables()"
```

6. **启动服务**
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 前端部署

1. **安装依赖**
```bash
cd frontend
npm install
```

2. **配置环境**
```bash
# 复制环境配置
cp env.example .env.development
# 编辑API地址等配置
```

3. **启动开发服务器**
```bash
npm run serve
```

4. **生产构建**
```bash
npm run build
```

## 核心架构与处理原理

### 核心模块架构图

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                                  数据流处理架构                                        │
├─────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                     │
│  [原始反馈] -> [数据预处理] -> [智能筛选] -> [LLM深度分析] -> [聚类引擎] -> [优先级计算]     │
│       │              │             │              │            │             │       │
│   多渠道接入      质量控制      传统ML筛选     增强分析引擎    主题聚类     多维度评分     │
│                                                                                     │
└─────────────────────────────────────────────────────────────────────────────────────┘
```

### 1. 核心配置模块 (/core)

#### 1.1 配置管理 (config.py)
**处理原理**：
- 基于Pydantic的强类型配置管理
- 支持环境变量和.env文件自动加载
- 提供LLM API、数据库、分析引擎等全局配置

**关键配置项**：
```python
# LLM引擎配置
openai_model: str = "gpt-4"
google_model: str = "gemini-pro"

# 分析引擎参数
sentiment_threshold: float = 0.5      # 情感分析阈值
urgency_threshold: float = 0.7        # 紧急度阈值
min_cluster_size: int = 5             # HDBSCAN最小聚类大小

# 决策框架权重
priority_weights = {
    "feedback_count": 0.4,
    "sentiment_score": 0.3,  
    "urgency_score": 0.3
}
```

#### 1.2 数据库管理 (database.py)
**处理原理**：
- 异步MongoDB连接池管理
- 基于Beanie ODM的文档模型初始化
- 提供数据库健康检查和统计功能

**核心功能**：
```python
# 异步连接管理
async def connect_to_mongo() -> None
async def init_database() -> None

# 健康检查
async def health_check() -> bool
async def get_collection_stats() -> Dict
```

### 2. 数据预处理模块 (/services/data_ingestion)

#### 2.1 数据清洗流程 (preprocessor.py)
**处理原理**：
多层次的数据清洗和标准化流程，确保反馈数据质量。

**处理步骤**：
1. **HTML标签清理**: 使用BeautifulSoup移除HTML标签和实体
2. **模板文本移除**: 正则匹配移除"发送自iPhone"等模板文本
3. **表情符号处理**: 可选保留或移除，前后添加空格便于处理
4. **空白字符标准化**: 压缩多余空格，清理行首行尾
5. **标点符号规范化**: 限制连续标点符号数量（最多3个）
6. **语言检测**: 基于字符比例的简单中英文检测
7. **关键词提取**: 分词+停用词过滤的基础关键词提取
8. **质量评估**: 综合长度、信息密度、语言连贯性的质量打分

**质量评估算法**：
```python
def _assess_quality(self, text: str) -> float:
    if len(text) < 10: return 0.1      # 长度检查
    if len(text) > 2000: return 0.8    # 长度上限
    
    # 信息密度 = 有效字符比例
    info_density = len(text.strip()) / len(text)
    
    # 语言连贯性（基于词汇多样性）
    words = text.split()
    unique_ratio = len(set(words)) / len(words) if words else 0
    
    return min((info_density + unique_ratio) / 2, 1.0)
```

### 3. 智能预筛选模块 (/services/preprocessing)

#### 3.1 传统ML预筛选 (intelligent_filter.py)
**处理原理**：
使用传统机器学习和深度学习模型对反馈进行初步筛选，减少需要LLM处理的数据量，降低成本。

**核心算法**：
- **内容质量评估**: 文本长度、信息密度、可读性分析
- **情感强度分析**: BERT情感模型 + 关键词匹配
- **业务相关性**: 基于预定义关键词库的TF-IDF匹配
- **紧急性检测**: 紧急关键词权重匹配
- **用户价值评估**: 基于用户元数据的价值计算
- **新颖性检测**: BERT向量相似度计算

**决策算法**：
```python
def _decide_llm_processing(self, priority_score, quality_score, novelty_score):
    # 高优先级 + 高质量 + 高新颖性 = LLM处理
    if priority_score >= 0.7 and quality_score >= 0.6:
        return True, "高优先级高质量反馈"
    
    # 中等质量但新颖 = LLM处理
    if novelty_score >= 0.8 and quality_score >= 0.4:
        return True, "新颖反馈需要深度分析"
        
    # 其他情况跳过LLM处理
    return False, "优先级不足或质量较低"
```

### 4. LLM深度分析引擎 (/services/analysis)

#### 4.1 增强LLM分析器 (enhanced_llm_analyzer.py)
**处理原理**：
对通过预筛选的高价值反馈进行多维度深度分析，提取结构化洞察。

**分析维度框架**：
```python
@dataclass
class DeepAnalysisResult:
    # 基础维度
    primary_sentiment: str           # positive/negative/neutral
    sentiment_intensity: float       # 0-1
    urgency_level: str              # critical/high/medium/low
    urgency_score: float            # 0-1
    
    # 需求维度
    requirement_type: str           # functional/non_functional/technical/business
    requirement_category: str       # bug_fix/feature_request/improvement
    requirement_priority: str       # must_have/should_have/could_have
    
    # 影响维度
    impact_scope: str              # individual/team/department/company
    impact_frequency: str          # always/often/sometimes/rarely
    user_journey_stage: str        # onboarding/daily_use/advanced_use
    
    # 技术维度
    technical_complexity: str       # low/medium/high/very_high
    implementation_effort: str      # hours/days/weeks/months
    dependency_level: str          # independent/low_dependency/blocking
    
    # 业务维度
    business_value: str            # revenue/retention/acquisition
    strategic_alignment: str       # core/important/nice_to_have
    competitive_advantage: str     # differentiator/parity/table_stakes
    
    # 用户维度
    user_segment: str             # new_users/power_users/enterprise
    user_pain_level: str          # blocker/major_friction/minor_inconvenience
    user_workaround: str          # 用户当前解决方案
    
    # 洞察维度
    root_cause: str               # 问题根本原因
    solution_suggestion: str       # 建议解决方案
    related_areas: List[str]      # 相关功能区域
```

**LLM提示词工程**：
- 结构化的多维度分析提示词模板
- 基于业务场景的专业术语引导
- JSON格式输出确保结果可解析
- 双引擎备份（OpenAI + Gemini）提高可用性

### 5. 聚类分析引擎 (/services/decision)

#### 5.1 主题聚类 (clustering_engine.py)
**处理原理**：
使用HDBSCAN算法对用户反馈进行主题聚类，自动发现问题模式。

**技术栈**：
```python
# 特征提取
- SentenceTransformer('all-MiniLM-L6-v2')  # 句向量
- TfidfVectorizer(max_features=1000)       # TF-IDF回退

# 聚类算法
- HDBSCAN(min_cluster_size=5, min_samples=3)

# 聚类评估
- 反馈数量统计
- 平均情感/紧急度得分
- 时间分布分析
```

**聚类流程**：
1. **特征提取**: 优先使用句向量，失败时回退到TF-IDF
2. **聚类执行**: HDBSCAN密度聚类，自动确定聚类数量
3. **后处理**: 小聚类合并，噪声点处理
4. **主题生成**: 基于高频关键词生成聚类主题
5. **问题卡片**: 转换聚类为结构化问题卡片

### 6. 高级优先级引擎 (/services/decision)

#### 6.1 多维度优先级计算 (advanced_priority_engine.py)
**处理原理**：
融合LLM分析结果和传统算法，实现科学的优先级排序。

**计算框架**：
```python
# 六维度权重配置
dimension_weights = {
    "impact": 0.25,        # 影响力权重
    "urgency": 0.20,       # 紧急性权重  
    "effort": 0.15,        # 实现成本权重 (负向)
    "business_value": 0.20, # 商业价值权重
    "strategic": 0.10,     # 战略匹配权重
    "user_voice": 0.10     # 用户声音权重
}

# 总体得分公式
overall_score = (
    impact * 0.25 + 
    urgency * 0.20 + 
    (100 - effort) * 0.15 +  # 成本越低越好
    business_value * 0.20 + 
    strategic * 0.10 + 
    user_voice * 0.10
)
```

**业务规则引擎**：
```python
business_rules = {
    "security_multiplier": 1.5,      # 安全问题优先级倍数
    "compliance_multiplier": 1.3,    # 合规问题倍数
    "vip_user_multiplier": 1.2,      # VIP用户反馈倍数
    "critical_bug_threshold": 0.8,   # 严重Bug阈值
}
```

**时间衰减模型**：
```python
def calculate_time_decay(feedback_age_days):
    half_life = 30  # 30天半衰期
    decay_factor = 0.5 ** (feedback_age_days / half_life)
    return max(decay_factor, 0.1)  # 最小保留10%权重
```

### 7. 行动生成器 (/services/visualization)

#### 7.1 可执行行动规划 (action_generator.py)
**处理原理**：
将分析结果转化为具体的可执行行动项和项目计划。

**行动类型映射**：
```python
class ActionType(Enum):
    BUG_FIX = "bug_fix"
    FEATURE_DEVELOPMENT = "feature_development"
    UX_IMPROVEMENT = "ux_improvement"
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    INTEGRATION = "integration"
    RESEARCH = "research"
```

**团队能力矩阵**：
```python
team_capabilities = {
    "product": ["需求分析", "产品设计", "用户研究"],
    "engineering": ["前端开发", "后端开发", "API开发"],
    "design": ["UI设计", "UX设计", "交互设计"],
    "qa": ["功能测试", "性能测试", "自动化测试"],
}
```

**工作量估算规则**：
```python
effort_estimation_rules = {
    "simple_ui_change": "2-4小时",
    "complex_backend_feature": "1-3周",
    "third_party_integration": "1-2周",
    "performance_optimization": "3-10天",
}
```

### 8. 数据流处理流程

#### 完整处理管道：

```mermaid
graph TD
    A[原始反馈] --> B[数据预处理]
    B --> C[质量评估]
    C --> D{质量检查}
    D -->|通过| E[智能预筛选]
    D -->|不通过| F[丢弃/标记]
    E --> G{ML筛选决策}
    G -->|高价值| H[LLM深度分析]
    G -->|低价值| I[简单分类存储]
    H --> J[多维度洞察提取]
    J --> K[聚类分析]
    K --> L[优先级计算]
    L --> M[行动规划生成]
    M --> N[仪表盘可视化]
```

### 9. 性能优化策略

- **批处理机制**: 支持批量处理减少API调用
- **缓存策略**: Redis缓存分析结果和模型输出
- **异步处理**: 全异步架构提高并发性能
- **模型热备**: 多LLM引擎备份确保高可用性
- **智能筛选**: 传统ML预筛选减少LLM处理量
- **增量更新**: 支持增量分析和聚类更新

## API接口

### 反馈管理
- `POST /api/v1/feedback/` - 创建反馈
- `GET /api/v1/feedback/` - 获取反馈列表
- `GET /api/v1/feedback/{id}` - 获取反馈详情
- `DELETE /api/v1/feedback

### 分析引擎
- `POST /api/v1/analysis/clustering/trigger` - 触发聚类分析
- `POST /api/v1/analysis/priority/calculate` - 计算优先级
- `GET /api/v1/analysis/issues` - 获取问题列表

### 数据看板
- `GET /api/v1/dashboard/overview` - 获取概览数据
- `GET /api/v1/dashboard/charts/sentiment-trend` - 情感趋势
- `GET /api/v1/dashboard/charts/topic-distribution` - 主题分布

## 配置说明

### 数据库配置
```python
DATABASE_URL = "postgresql://user:password@localhost:5432/feedback_db"
```

### LLM API配置
```python
OPENAI_API_KEY = "your_openai_api_key"
OPENAI_BASE_URL = "https://api.openai.com/v1"
GEMINI_API_KEY = "your_gemini_api_key"
```

### 分析引擎配置
```python
# 聚类参数
MIN_CLUSTER_SIZE = 5
MIN_SAMPLES = 3

# 优先级权重
PRIORITY_WEIGHTS = {
    "feedback_count": 0.3,
    "sentiment_intensity": 0.2,
    "urgency_score": 0.3,
    "business_impact": 0.2
}
```

## 使用指南

### 1. 数据导入
- 手动录入反馈数据
- 批量导入CSV文件
- API接口自动接入

### 2. 分析流程
1. 数据预处理和质量检查
2. LLM分析生成洞察
3. 主题聚类形成问题卡片
4. 优先级计算和排序
5. 生成决策建议

### 3. 结果查看
- 数据看板查看整体情况
- 问题管理页面处理具体问题
- 分析报告导出决策依据

## 开发说明

### 代码规范
- 使用Pascal命名约定
- 严格的错误处理
- 完整的日志记录
- 符合RESTful API设计

### 测试
```bash
# 后端测试
cd backend
pytest

# 前端测试
cd frontend
npm run test
```

### 贡献指南
1. Fork项目
2. 创建特性分支
3. 提交更改
4. 推送到分支
5. 创建Pull Request

## 许可证

[MIT License](LICENSE)

## 联系方式

项目负责人：PEI
邮箱：[邮箱地址]

## 更新日志

详见 [Updates.md](Updates.md) 

# 爬虫数据原来的处理逻辑
```mermaid
flowchart TD
    A[前端创建爬虫任务] --> B[Spider API - /qimai/create]
    B --> C[SpiderManager.create_qimai_task]
    C --> D[创建QimaiSpider实例]
    D --> E[任务存储在内存 tasks dict]
    
    F[前端运行任务] --> G[Spider API - /task/run]
    G --> H[SpiderManager.run_task_async]
    H --> I[QimaiSpider.fetch_data 抓取数据]
    I --> J[数据存储在 SpiderResult.data 中]
    J --> K[任务状态变为 completed]
    
    L[前端导入数据] --> M[Spider API - /task/task_id/import-data]
    M --> N{检查任务状态}
    N -->|completed| O[调用 adapter_manager.batch_import_data]
    N -->|not completed| P[返回错误：任务未完成]
    
    O --> Q{batch_import_data 方法存在吗?}
    Q -->|不存在| R[❌ 错误：方法未实现]
    Q -->|存在| S[数据转换和存储]
    
    T[前端查看反馈列表] --> U[Feedback API - /api/v1/feedback/]
    U --> V[查询 UserFeedback 集合]
    V --> W[返回存储的反馈数据]
    
    style R fill:#ff9999
    style Q fill:#ffcc99
```

```mermaid
flowchart TD
    A[🎯 前端用户操作] --> B[创建爬虫任务]
    B --> C[Spider API 接收请求]
    C --> D[SpiderManager 创建任务]
    D --> E[QimaiSpider 实例化]
    
    F[📲 运行爬虫任务] --> G{选择执行方式}
    G -->|快速执行+导入| H[quick-run-with-import API]
    G -->|普通执行| I[run-task API]
    
    H --> J[同步执行爬虫]
    I --> K[异步执行爬虫]
    J --> L[🕷️ QimaiSpider.fetch_data]
    K --> L
    
    L --> M[抓取七麦数据]
    M --> N[数据存储在 SpiderResult]
    
    H --> O[✅ 自动调用 batch_import_data]
    N --> O
    O --> P[DataAdapterRegistry 处理]
    P --> Q[_convert_spider_data_to_feedback]
    Q --> R[创建 UserFeedback 文档]
    R --> S[💾 保存到 MongoDB]
    
    T[📋 前端查看反馈列表] --> U[Feedback API]
    U --> V[查询 UserFeedback 集合]
    S --> V
    V --> W[📊 返回真实数据]
    
    X[🔄 手动导入流程] --> Y[task/task_id/import-data API]
    N --> Y
    Y --> P
    
    style O fill:#90EE90
    style S fill:#90EE90
    style W fill:#90EE90
    style H fill:#FFE4B5
    style P fill:#E6E6FA
```