# Agentic AI Job Hunter

一个面向校招 AI Engineer 笔试题的 Python 项目：自动搜索、筛选、整理百度和字节跳动校招 / 实习岗位，并输出结构化结果。

当前版本的重点不是“大而全”，而是把这道题要求的几个点做成一个可讲、可跑、可恢复的交付：

- 多网站抓取
- Agent 化编排
- LangGraph 工作流
- 规则化岗位评估
- 状态持久化与断点恢复
- 基础鲁棒性设计

## 项目亮点

- `LangGraph` 驱动主流程，不再是手写 `while True`。
- 已拆成多 Agent 角色：`SupervisorAgent`、`QueryPlannerAgent`、`SiteResearchAgent`、`JDEvaluatorAgent`。
- `JobResearcher` 退化为共享运行时，负责状态、队列、数据集和工具访问，不再承载全部职责。
- 输出不仅有 `jobs.json / jobs.csv`，还有带决策轨迹的 `report.md`。
- 内置失败重试、站点冷却、dead-letter 队列和断点续跑。

## 架构概览

```text
User Goal: 收集 50 条 AI Engineer 校招岗位
        |
        v
LangGraph Workflow
bootstrap -> plan_next_action -> execute_action -> evaluate_progress -> finish/loop
        |
        +-- SupervisorAgent
        |     负责验证、停滞检测、重启、终止判断
        |
        +-- QueryPlannerAgent
        |     负责站点选择、站点配额平衡、fallback 策略
        |
        +-- SiteResearchAgent
        |     负责抓取任务执行
        |
        +-- JDEvaluatorAgent
        |     负责岗位判定、技术标签抽取、技能摘要生成
        |
        +-- JobResearcher
              共享运行时，维护状态、队列、去重、导出
```

## 仓库结构

```text
job_agent_system.py          # 薄入口，保持 python job_agent_system.py 可运行
job_agent/
  adapters/                 # 百度 / 字节工具层
  agents/                   # 多 Agent 角色
  graph/                    # LangGraph 状态图
  config.py                 # 配置项
  state.py                  # 持久化状态
  models.py                 # 数据模型
  dataset.py                # 去重与验证
  heuristics.py             # 规则判断
  http.py                   # HTTP retry session
config/
  bytedance_seed_urls.json  # 字节种子职位
outputs/                    # 示例输出
docs/                       # 面试讲解和设计文档
requirements.txt
```

## 运行方式

环境建议：`Python 3.10+`

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行

```bash
python job_agent_system.py
```

### 3. 重置状态

```bash
rm outputs/state.json
```

如果你不删除 `outputs/state.json`，系统会从上次状态继续执行。

## 输出文件

- `outputs/jobs.json`：结构化岗位结果
- `outputs/jobs.csv`：便于查看和筛选的表格版本
- `outputs/report.md`：运行报告，包含 planner 决策、批次摘要、站点健康度
- `outputs/state.json`：运行状态，支持断点恢复

## 当前实现策略

- 岗位筛选：规则化 evaluator，强调确定性和零 API 成本
- 技术标签：基于关键词模式抽取
- 技能摘要：从 JD 中抽取高价值短句，压缩成更适合展示的摘要
- 任务规划：优先主队列，再做多站点平衡，再走 fallback
- 鲁棒性：HTTP retry、站点 cooldown、任务重试、dead-letter

## 适合面试怎么讲

- 这不是一个普通爬虫，而是一个目标驱动的 Agent 系统。
- `LangGraph` 负责显式工作流，多个 Agent 各司其职。
- 当前 evaluator 仍以规则为主，这是为了稳定、便宜、可解释。
- 如果要继续升级，最直接的方向是把 `QueryPlannerAgent` 和 `JDEvaluatorAgent` 做成规则版 + LLM 版双实现。

## 文档索引

- [工作流说明](./docs/workflow.md)
- [技术栈说明](./docs/tech_stack.md)
- [面试问答](./docs/interview_qa.md)
- [当前局限](./docs/current_limitations.md)
- [改进计划](./plen.md)

## 说明

这是一个“笔试可交付版本”，目标是把题目要求讲清楚、跑通、可展示，而不是把它做成通用招聘平台产品。仓库里保留了一些工程化设计，是为了让答辩时更容易说明架构能力和取舍。
