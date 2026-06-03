# 旅游规划Agent使用说明

## 前置准备

1. **安装 Ollama**
   - 下载并安装：https://ollama.com/
   - 启动 Ollama 服务

2. **下载 LLM 模型**
   ```bash
   ollama pull llama3.2
   ```

3. **安装项目依赖**
   ```bash
   pip install -r requirements.txt
   ```

## 运行方式

### 方式一：交互式运行
```bash
python trip_planner_agent.py
```

### 方式二：修改默认城市和天数
编辑 `trip_planner_agent.py` 中的 `main()` 函数，修改默认值。

## 工作流程

```
[天气查询] → [景点/美食搜索] → [AI行程规划] → [结果输出]
```

## 技术栈

- **LangGraph**：构建多步骤工作流
- **Ollama**：本地 LLM 推理
- **高德MCP**：地图、天气、POI 数据
- **Python Async**：异步任务执行
