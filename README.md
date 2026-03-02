# agent-cli-toolcalling

一个偏“工程化”的 CLI Agent 雏形项目（Python）。重点展示：

- Tool Calling / Function Calling：工具注册、参数解析、结果回传
- 执行前确认（confirm-before-run）与安全边界
- Checkpoint / session 管理（便于恢复与调试）
- MCP 集成（示例）

> 这是从个人学习/原型代码中清洗出来的作品集版本：已移除 `.env`、缓存、会话数据与无关前端文件。

## 目录
- `agent_cli.py`：CLI 入口
- `agent_core.py`：核心 Agent 逻辑（规划/解析/调用）
- `tool_confirmation.py`：执行前确认
- `checkpoint_manager.py` / `session_manager.py`：会话与 checkpoint
- `mcp_integration.py` / `fastmcp_integration.py`：MCP 接入示例
- `tools/`：工具实现（文件/时间/系统/web 等）

## 运行

```bash
pip install -r requirements.txt
python agent_cli.py
```

> 说明：依赖项后续会继续精简与补齐；优先保证代码结构清晰、可读、可演示。
