# 简化版LLM洞察生成系统使用指南

## 📋 概述

这是一个简化的LLM洞察生成系统，按照PEI的要求，去除了复杂的闭环学习机制，专注于核心的洞察生成功能。

## 🚀 核心功能

### 1. 智能洞察生成
- **趋势洞察**：识别用户反馈中的趋势变化和模式
- **机会洞察**：发现产品改进和创新的机会点
- **风险洞察**：识别潜在的产品风险和用户流失风险
- **用户洞察**：分析不同用户群体的需求和痛点

### 2. 执行计划制定
- **智能优先级**：P0(紧急)-P3(低)自动分配
- **团队分工**：engineering/product/design/marketing自动匹配
- **时间规划**：预估工作量和建议时间线
- **成功指标**：明确的验收标准和KPI

### 3. 数据分析
- **情感分析**：positive/negative/neutral分布
- **类别分析**：performance/feature/ui_ux等分类
- **优先级分析**：高中低优先级分布统计

## 📁 文件结构

```
backend/
├── app/services/insights/
│   ├── __init__.py
│   └── llm_insight_generator.py      # 核心洞察生成器
├── app/api/
│   └── insights.py                   # API接口
├── examples/
│   └── llm_insights_demo.py          # 完整演示脚本
└── simple_insights_test.py           # 简单测试脚本
```

## 🔧 快速开始

### 1. 环境配置

```bash
# 设置OpenAI API密钥（可选，不设置将使用模拟模式）
export OPENAI_API_KEY="your-api-key-here"
export OPENAI_BASE_URL="https://api.openai.com/v1"
```

### 2. 运行测试

```bash
# 简单测试
cd backend
python simple_insights_test.py

# 完整演示
python examples/llm_insights_demo.py
```

### 3. 启动API服务

```bash
# 启动FastAPI服务
cd backend
python -m uvicorn app.main:app --reload --port 8000

# 访问演示接口
curl http://localhost:8000/api/v1/insights/demo
```

## 🌐 API接口

### 1. 生成洞察和执行计划

```bash
POST /api/v1/insights/generate
```

**请求体：**
```json
{
  "feedback_limit": 50,
  "include_action_plans": true,
  "filters": {
    "sentiment": "negative",
    "category": "performance"
  }
}
```

**响应：**
```json
{
  "success": true,
  "insights": [
    {
      "title": "性能问题影响用户体验",
      "description": "用户反馈显示登录和启动速度是主要痛点",
      "insight_type": "risk",
      "confidence_score": 0.85,
      "impact_level": "high",
      "business_impact": "可能导致用户流失，影响留存率"
    }
  ],
  "action_plans": [
    {
      "title": "优化应用启动性能",
      "priority": "P0",
      "estimated_effort": "2-3周",
      "owner_team": "engineering",
      "timeline": "立即开始，2周内完成",
      "action_steps": [
        {"step": 1, "description": "性能基准测试", "duration": "2天"},
        {"step": 2, "description": "瓶颈分析", "duration": "3天"},
        {"step": 3, "description": "优化实施", "duration": "1周"}
      ]
    }
  ]
}
```

### 2. 演示接口

```bash
GET /api/v1/insights/demo
```

使用预设的模拟数据展示完整的洞察生成过程。

### 3. 健康检查

```bash
GET /api/v1/insights/health
```

## 💡 使用示例

### Python代码示例

```python
import asyncio
from app.services.insights.llm_insight_generator import LLMInsightGenerator

async def generate_insights():
    # 配置
    config = {
        "openai_api_key": "your-api-key",
        "openai_base_url": "https://api.openai.com/v1"
    }
    
    # 创建生成器
    generator = LLMInsightGenerator(config)
    
    # 准备反馈数据
    feedback_data = [
        {
            "id": "feedback_1",
            "text": "App启动太慢了，等了很久才打开",
            "filter_result": {
                "sentiment": "negative",
                "category": "performance",
                "priority_score": 0.8,
                "extracted_keywords": ["启动", "慢", "等待"]
            }
        }
    ]
    
    # 生成洞察
    insights = await generator.generate_insights_from_feedback(feedback_data)
    
    # 生成执行计划
    context = {"business_context": "产品性能优化"}
    plans = await generator.generate_action_plans_from_insights(insights, context)
    
    return insights, plans

# 运行
insights, plans = asyncio.run(generate_insights())
```

### curl示例

```bash
# 获取演示数据
curl -X GET "http://localhost:8000/api/v1/insights/demo" \
  -H "Content-Type: application/json"

# 生成洞察
curl -X POST "http://localhost:8000/api/v1/insights/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "feedback_limit": 10,
    "include_action_plans": true,
    "filters": {"sentiment": "negative"}
  }'
```

## 📊 输出格式

### 洞察结果

```json
{
  "insight_id": "insight_20241228_143022_0",
  "title": "移动端用户体验问题突出",
  "description": "多个用户反馈移动端界面操作困难，按钮过小，需要优化移动端适配",
  "insight_type": "risk",
  "confidence_score": 0.75,
  "impact_level": "high",
  "supporting_evidence": [
    "用户反馈：移动端界面太小，按钮点击困难",
    "数据显示：移动端用户占比60%，满意度低于桌面端"
  ],
  "affected_user_segments": ["移动端用户", "新用户"],
  "business_impact": "影响移动端用户体验，可能导致用户流失",
  "generated_at": "2024-12-28T14:30:22"
}
```

### 执行计划

```json
{
  "plan_id": "plan_20241228_143022_0",
  "title": "移动端界面优化计划",
  "summary": "针对移动端用户体验问题，优化界面布局和交互设计",
  "priority": "P1",
  "estimated_effort": "3-4周",
  "timeline": "2周内启动，1个月内完成",
  "owner_team": "design",
  "success_metrics": [
    "移动端用户满意度提升20%",
    "界面操作成功率提升15%",
    "用户投诉量减少30%"
  ],
  "action_steps": [
    {"step": 1, "description": "移动端用户体验调研", "owner": "UX设计师", "duration": "1周"},
    {"step": 2, "description": "界面原型设计", "owner": "UI设计师", "duration": "1周"},
    {"step": 3, "description": "开发实现", "owner": "前端工程师", "duration": "2周"}
  ],
  "risk_assessment": "设计变更可能影响现有用户习惯，需要逐步推广",
  "expected_outcome": "显著提升移动端用户体验，减少相关投诉"
}
```

## 🎯 主要优势

1. **简单易用**：去除复杂的闭环学习，专注核心功能
2. **快速部署**：使用模拟数据，无需复杂的数据库配置
3. **智能分析**：基于LLM的深度洞察生成
4. **可扩展性**：清晰的模块化设计，易于扩展
5. **实用性强**：生成的执行计划具有实际可操作性

## 🔮 后续扩展

1. **数据库集成**：连接真实的反馈数据库
2. **多模型支持**：支持不同的LLM模型
3. **定制化配置**：支持行业特定的洞察模板
4. **可视化界面**：开发Web界面进行交互式分析
5. **实时处理**：支持实时反馈数据流处理

## 🛠️ 技术栈

- **Python 3.8+**
- **FastAPI**: Web框架
- **OpenAI GPT-4**: LLM模型
- **Pydantic**: 数据验证
- **asyncio**: 异步处理

## 📝 注意事项

1. 如果没有设置OpenAI API密钥，系统将使用模拟数据进行演示
2. 生成的洞察和执行计划基于LLM分析，建议人工审核后使用
3. 模拟数据仅用于演示，实际使用时需要连接真实的反馈数据源
4. API密钥使用请注意安全性，不要在代码中硬编码

## 🤝 支持

如有问题或建议，请查看：
- 运行测试脚本进行基本验证
- 查看API文档了解接口详情
- 参考演示代码学习使用方法 