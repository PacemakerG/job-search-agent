# 技术栈说明

## 语言与依赖

- Python 3.10+
- `requests`
- `langgraph`

依赖安装：

```bash
pip install -r requirements.txt
```

## 为什么用了 LangGraph

这道题本质上不是“爬虫题”，而是“Agent 设计题”。

我选择 `LangGraph` 的原因：

- 工作流天然适合建模为状态图
- 节点和条件边更容易解释给面试官
- 比手写 `while True` 更利于后续扩展 LLM planner / evaluator

当前图结构已经落地：

```text
bootstrap -> plan_next_action -> execute_action -> evaluate_progress
```

## 为什么当前 evaluator 还是规则式

这是一个面试交付的工程取舍，不是能力缺失。

- 目标网站基本是结构化接口
- 规则更稳定、零 API 成本、可重复
- 笔试环境下更容易跑通和讲清楚
- 我已经把 `JDEvaluatorAgent` 的职责单独拆出来，后续可以无痛替换成 LLM 版

## 核心模块

### 编排层

- `job_agent/graph/workflow.py`
- `job_agent/agents/master.py`

### Agent 层

- `SupervisorAgent`
- `QueryPlannerAgent`
- `SiteResearchAgent`
- `JDEvaluatorAgent`

### 工具层

- `BaiduCampusAdapter`
- `ByteDanceCampusAdapter`
- `http.py`

### 运行时与数据层

- `JobResearcher`
- `Dataset`
- `PersistentState`
- `models.py`

## 当前工程亮点

- 入口脚本很薄，核心逻辑已经模块化
- 多 Agent 职责清晰
- 状态和报告可观测
- 支持重试、cooldown、dead-letter
- 保留 `python job_agent_system.py` 这个简单运行入口

## 可继续扩展的方向

- LLM 版 `QueryPlannerAgent`
- LLM 版 `JDEvaluatorAgent`
- SQLite checkpoint
- 更多站点 adapter
- 更细的测试体系
