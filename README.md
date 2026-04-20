# Agentic AI Job Hunter

一个用于校招笔试场景的 Python 项目，用于自动搜索、筛选并整理百度、字节跳动等招聘网站中的 AI Engineer 相关校招 / 实习岗位，输出结构化结果，并支持状态持久化与断点恢复。

## 项目目标

本项目的目标不是实现一个通用招聘平台，而是围绕笔试题要求，完成一个可运行、可解释、可展示的 Agent 化岗位收集系统。重点验证以下能力：

- 多站点岗位抓取
- 基于工作流的 Agent 编排
- 岗位规则评估与结果结构化
- 状态持久化与断点恢复
- 基础异常恢复与鲁棒性设计

## 已实现能力

当前版本完成了以下核心功能：

- 从多个招聘站点抓取岗位信息
- 使用 `LangGraph` 构建主流程，而不是手写循环控制
- 将任务拆分为多个职责明确的 Agent
- 基于规则判断岗位是否属于目标 AI Engineer 岗位
- 抽取技术标签与技能摘要
- 输出 `json / csv / markdown report`
- 支持失败重试、站点冷却、dead-letter 和断点续跑

## 核心设计

### 1. 工作流驱动，而不是单体脚本

项目使用 `LangGraph` 驱动主流程：

```text
bootstrap -> plan_next_action -> execute_action -> evaluate_progress -> finish/loop
```

这样做的目的是把“任务规划、任务执行、进度评估、终止判断”显式拆开，便于展示 Agent 系统的流程控制能力，也便于后续扩展。

### 2. 多 Agent 分工

系统将不同职责拆分为多个 Agent：

- `SupervisorAgent`
  负责运行状态检查、停滞检测、终止判断和重启控制
- `QueryPlannerAgent`
  负责站点选择、抓取配额平衡和 fallback 策略
- `SiteResearchAgent`
  负责实际抓取任务执行
- `JDEvaluatorAgent`
  负责岗位判定、技术标签抽取和技能摘要生成

其中 `JobResearcher` 不再承担全部业务逻辑，而是作为共享运行时，统一管理状态、队列、数据集和工具访问。

### 3. 规则化岗位评估

当前版本的岗位评估采用规则方案，而不是 LLM 方案，主要考虑：

- 结果稳定，便于复现
- 没有额外 API 成本
- 判断逻辑可解释，适合笔试和答辩展示

规则主要用于：

- 判断岗位是否属于 AI Engineer / 相关方向
- 提取技术关键词
- 生成简洁技能摘要

### 4. 状态持久化与恢复

系统会将运行状态写入 `outputs/state.json`。
在程序中断或站点请求失败后，可以从已有状态继续执行，而不必从头开始。

### 5. 基础鲁棒性设计

为避免任务因单点失败直接中断，当前实现加入了以下机制：

- HTTP retry
- 站点 cooldown
- 任务重试
- dead-letter 队列
- 去重与基本数据校验

这些设计的目标不是做到完整生产级，而是体现对真实抓取场景中失败恢复问题的考虑。

## 架构概览

```text
User Goal: 收集 50 条 AI Engineer 校招岗位
        |
        v
LangGraph Workflow
bootstrap -> plan_next_action -> execute_action -> evaluate_progress -> finish/loop
        |
        +-- SupervisorAgent
        +-- QueryPlannerAgent
        +-- SiteResearchAgent
        +-- JDEvaluatorAgent
        +-- JobResearcher
```

## 仓库结构

```text
job_agent_system.py          # 程序入口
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
docs/                       # 设计说明文档
requirements.txt
```

## 运行方式

环境建议：`Python 3.10+`

安装依赖：

```bash
pip install -r requirements.txt
```

运行项目：

```bash
python job_agent_system.py
```

重置状态：

```bash
rm outputs/state.json
```

如果不删除 `outputs/state.json`，系统会从上次状态继续执行。

## 输出文件

程序运行后会生成以下结果：

- `outputs/jobs.json`：结构化岗位数据
- `outputs/jobs.csv`：便于查看和筛选的表格结果
- `outputs/report.md`：运行报告，包含 planner 决策、批次摘要和站点健康度
- `outputs/state.json`：持久化运行状态

## 技术取舍

这个项目有意做了一些取舍：

- 没有追求覆盖更多招聘平台，而是优先完成多站点抓取 + Agent 编排 + 可恢复执行
- 没有直接引入 LLM 做岗位判断，而是优先保证结果稳定和可解释
- 保留了一定工程化设计，是为了让系统在笔试场景下不仅“能跑”，也能清楚说明设计思路

## 后续可扩展方向

如果继续完善，优先级较高的方向包括：

- 为 `QueryPlannerAgent` 增加规则版与 LLM 版双实现
- 为 `JDEvaluatorAgent` 增加更细粒度的岗位分类能力
- 增加更多招聘站点适配器
- 引入更完整的监控与指标统计

## 文档索引

- [工作流说明](./docs/workflow.md)
- [技术栈说明](./docs/tech_stack.md)
- [面试问答](./docs/interview_qa.md)
- [当前局限](./docs/current_limitations.md)

## 说明

这是一个面向校招笔试场景的交付版本。
项目重点是展示任务编排、规则评估、状态恢复和工程化拆分能力，而不是实现完整招聘平台。
