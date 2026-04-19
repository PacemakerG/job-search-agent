# 面试问答

## Q1：这和普通爬虫有什么区别？

普通爬虫是固定流程：写死 URL、抓取、解析、存储。

这个项目的区别在于它是目标驱动的 Agent 工作流：

- `SupervisorAgent` 负责目标检查和停滞控制
- `QueryPlannerAgent` 负责决定下一步动作
- `SiteResearchAgent` 负责执行抓取任务
- `JDEvaluatorAgent` 负责岗位判断和技能摘要
- `LangGraph` 负责把这些角色串成显式状态图

所以它不是“把网页抓下来就结束”，而是“围绕目标持续规划、执行、评估、修正”。

## Q2：为什么用了 LangGraph？

因为这道题的核心考点之一就是 Agent 编排能力。

我用 `LangGraph` 做了 4 个节点：

- `bootstrap`
- `plan_next_action`
- `execute_action`
- `evaluate_progress`

这样面试时可以很清楚地讲：

- 哪一步负责规划
- 哪一步负责调用工具
- 哪一步负责自我修正
- 哪一步负责终止判断

## Q3：Agent 怎么判断岗位是不是 AI Engineer？

当前是规则化 evaluator：

- 标题强信号：算法工程师、机器学习、大模型、LLM、NLP、CV、多模态等
- 工程师形态词：工程师、研发、研究员、实习生
- JD 技术信号：模型训练、推理、推荐、检索、RAG、PyTorch、CUDA 等
- 非目标岗位硬排除：前端、后端、销售、法务、HR、测试等

同时还会判断是否属于校招 / 实习 / 应届友好岗位。

## Q4：为什么没有直接上 LLM？

这是有意的。

笔试交付优先级是：

1. 先跑通
2. 先可解释
3. 先可展示

所以当前版本选择规则 evaluator，优点是：

- 稳定
- 免费
- 行为确定
- 好调试

但我已经把 evaluator 独立成 `JDEvaluatorAgent`，如果继续演进，完全可以换成 LLM 版。

## Q5：如果搜索结果不足 50 条怎么办？

现在有多层 fallback：

- 主路径先跑百度主关键词队列
- 字节跳动作为第二站点扩展路径
- 百度实习关键词作为 fallback
- 连续停滞后由 `SupervisorAgent` 触发重启

这不是简单顺序执行，而是 planner 会根据当前覆盖、数量和站点健康状态动态切换。

## Q6：如何避免死循环？

- 已访问 URL / job_id 会去重
- `SupervisorAgent` 维护停滞计数
- 站点进入 cooldown 时不会被 planner 继续调度
- 任务失败超过阈值会进入 dead-letter，而不是无限重试
- 达到目标后立刻退出

## Q7：做了哪些鲁棒性设计？

- HTTP retry + backoff
- 站点健康度记录
- cooldown 机制
- 任务级 retry
- dead-letter 队列
- 持久化 checkpoint

如果面试官问“为什么不算玩具”，这部分就是最好讲的工程化证据。

## Q8：如果要继续做，你下一步改什么？

我会优先做两件事：

- 给 `QueryPlannerAgent` 做规则版和 LLM 版双实现
- 给 `JDEvaluatorAgent` 做规则版和 LLM 版双实现

这样既能保留当前的稳定性，也能展示更强的 Agent 能力。

## Q9：这个项目有哪些诚实的局限？

- 站点还只有两个
- evaluator 还不是 LLM 版
- 测试体系不完整
- 不是一个通用招聘平台产品

但作为笔试交付，它已经把 Agent 编排、状态管理、恢复机制和可解释性都做出来了。
