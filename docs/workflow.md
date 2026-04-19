# 工作流说明

## 总体流程

```text
User Goal
  找到 50 条 AI Engineer 校招 / 实习岗位

LangGraph Workflow
  bootstrap
    -> plan_next_action
    -> execute_action
    -> evaluate_progress
    -> finish 或继续循环
```

## Agent 分工

### SupervisorAgent

- 初始化共享运行时
- 检查目标是否达成
- 监控停滞批次
- 控制重启
- 在站点 cooling down 时等待，而不是盲目空转

### QueryPlannerAgent

- 根据当前岗位数、站点覆盖和站点分布决定下一步动作
- 优先保证主队列推进
- 当第二站点样本过少时，主动平衡到字节跳动
- 当站点失败进入 cooldown 时，避开该站点

### SiteResearchAgent

- 执行单个抓取动作
- 调用 adapter 获取原始数据
- 将原始数据转换成 `JobCandidate`
- 调用 `JDEvaluatorAgent` 做岗位筛选和摘要提炼
- 成功后写入数据集，失败时触发重试或 dead-letter

### JDEvaluatorAgent

- 判断岗位是否属于 AI Engineer 方向
- 判断是否为校招 / 实习 / 应届友好岗位
- 提取 `tech_tags`
- 压缩 JD，生成 `requirements_summary`
- 产出 `confidence` 和解释原因

### JobResearcher

- 管理持久化状态
- 管理任务队列
- 管理去重和数据集
- 导出 JSON / CSV / Markdown 报告

## LangGraph 节点

### `bootstrap`

- 加载 `PersistentState`
- 构建 `JobResearcher`
- 快速验证是否已经满足目标

### `plan_next_action`

- 由 `QueryPlannerAgent` 决定动作：
  `baidu_primary` / `baidu_fallback` / `bytedance` / `idle`

### `execute_action`

- 由 `SiteResearchAgent` 执行站点任务
- 百度走分页搜索批次
- 字节走 seed + recommend 扩展

### `evaluate_progress`

- 由 `SupervisorAgent` 评估：
  是否达标、是否停滞、是否所有站点都在 cooldown、是否需要重启

## 数据流

```text
config/bytedance_seed_urls.json
    -> QueryPlannerAgent
    -> SiteResearchAgent
    -> Adapter.fetch_*
    -> JobCandidate
    -> JDEvaluatorAgent
    -> JobRecord
    -> Dataset
    -> outputs/jobs.json / jobs.csv / report.md
    -> outputs/state.json
```

## 断点恢复

- 所有核心运行状态写入 `outputs/state.json`
- 再次运行时自动恢复
- 删除 `outputs/state.json` 可以从零开始

## 鲁棒性设计

- HTTP 请求带 retry 和 backoff
- 站点健康状态记录在 `site_health`
- 连续失败达到阈值后站点进入 cooldown
- 任务失败后会重试
- 超过最大尝试次数进入 `dead_letters`

## 当前终止条件

- 有效岗位数 `>= 50`
- 使用的网站数 `>= 2`
- 所有输出字段完整
