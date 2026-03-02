# Gemini CLI 中的 MCP 服务器

本文档提供了在 Gemini CLI 中配置和使用模型上下文协议（MCP）服务器的指南。

## 什么是 MCP 服务器？

MCP 服务器是一个通过模型上下文协议向 Gemini CLI 暴露工具和资源的应用程序，使其能够与外部系统和数据源交互。MCP 服务器充当 Gemini 模型与您的本地环境或其他服务（如 API）之间的桥梁。

MCP 服务器使 Gemini CLI 能够：

- **发现工具：** 通过标准化的模式定义列出可用的工具、其描述和参数。
- **执行工具：** 使用定义的参数调用特定工具并接收结构化响应。
- **访问资源：** 读取服务器暴露的特定资源中的数据（文件、API 负载、报告等）。

借助 MCP 服务器，您可以扩展 Gemini CLI 的功能，执行超出其内置特性的操作，例如与数据库、API、自定义脚本或专用工作流交互。

## 核心集成架构

Gemini CLI 通过内置在核心包（`packages/core/src/tools/`）中的复杂发现和执行系统与 MCP 服务器集成：

### 发现层 (`mcp-client.ts`)

发现过程由 `discoverMcpTools()` 编排，它：

1.  **遍历配置的服务器：** 从您的 `settings.json` 文件中的 `mcpServers` 配置项获取服务器列表。
2.  **建立连接：** 使用适当的传输机制（Stdio、SSE 或可流式 HTTP）。
3.  **获取工具定义：** 使用 MCP 协议从每个服务器获取工具列表。
4.  **清理和验证：** 验证工具模式以确保与 Gemini API 的兼容性。
5.  **注册工具：** 在全局工具注册表中注册工具，并处理名称冲突。
6.  **获取和注册资源：** 如果服务器暴露了资源，则获取并注册。

### 执行层 (`mcp-tool.ts`)

每个发现的 MCP 工具都被包装在一个 `DiscoveredMCPTool` 实例中，该实例：

- **处理确认逻辑：** 基于服务器信任设置和用户偏好。
- **管理工具执行：** 使用适当的参数调用 MCP 服务器。
- **处理响应：** 针对 LLM 上下文和用户显示。
- **维护连接状态：** 处理超时。

### 传输机制

Gemini CLI 支持三种 MCP 传输类型：

- **Stdio 传输：** 生成子进程并通过 stdin/stdout 通信。
- **SSE 传输：** 连接到服务器发送事件（Server-Sent Events）端点。
- **可流式 HTTP 传输：** 使用 HTTP 流进行通信。

## 使用 MCP 资源

一些 MCP 服务器除了工具和提示外，还暴露上下文“资源”。Gemini CLI 会自动发现这些资源，并允许您在聊天中引用它们。

### 发现与列表

- 当发现过程运行时，CLI 会获取每个服务器的 `resources/list` 结果。
- `/mcp` 命令为每个连接的服务器显示一个“资源”部分，与“工具”和“提示”并列。

这将返回一个简洁的、包含 URI 和元数据的纯文本列表。

### 在对话中引用资源

您可以使用已知的引用本地文件的相同 `@` 语法：

```
@server://resource/path
```

资源 URI 将与文件系统路径一起出现在补全菜单中。当您提交消息时，CLI 会调用 `resources/read` 并将内容注入到对话中。

## 如何设置 MCP 服务器

Gemini CLI 使用 `settings.json` 文件中的 `mcpServers` 配置来定位和连接到 MCP 服务器。此配置支持具有不同传输机制的多个服务器。

### 在 settings.json 中配置 MCP 服务器

您可以通过两种主要方式在 `settings.json` 文件中配置 MCP 服务器：通过顶层的 `mcpServers` 对象定义特定服务器，以及通过 `mcp` 对象控制服务器发现和执行的全局设置。

#### 全局 MCP 设置 (`mcp`)

`settings.json` 中的 `mcp` 对象允许您为所有 MCP 服务器定义全局规则。

- **`mcp.serverCommand`** (字符串)：启动 MCP 服务器的全局命令。
- **`mcp.allowed`** (字符串数组)：允许的 MCP 服务器名称列表。如果设置了此项，则只会连接到列表中的服务器（与 `mcpServers` 对象中的键匹配）。
- **`mcp.excluded`** (字符串数组)：排除的 MCP 服务器名称列表。此列表中的服务器将不会被连接。

**示例：**

```json
{
  "mcp": {
    "allowed": ["my-trusted-server"],
    "excluded": ["experimental-server"]
  }
}
```

#### 服务器特定配置 (`mcpServers`)

`mcpServers` 对象是您定义希望 CLI 连接的每个 MCP 服务器的地方。

### 配置结构

将 `mcpServers` 对象添加到您的 `settings.json` 文件：

```json
{ ...文件包含其他配置对象
  "mcpServers": {
    "serverName": {
      "command": "path/to/server",
      "args": ["--arg1", "value1"],
      "env": {
        "API_KEY": "$MY_API_TOKEN"
      },
      "cwd": "./server-directory",
      "timeout": 30000,
      "trust": false
    }
  }
}
```

### 配置属性

每个服务器配置支持以下属性：

#### 必需项（以下之一）

- **`command`** (字符串)：用于 Stdio 传输的可执行文件路径。
- **`url`** (字符串)：SSE 端点 URL（例如 `"http://localhost:8080/sse"`）。
- **`httpUrl`** (字符串)：HTTP 流端点 URL。

#### 可选项

- **`args`** (字符串数组)：用于 Stdio 传输的命令行参数。
- **`headers`** (对象)：使用 `url` 或 `httpUrl` 时的自定义 HTTP 头部。
- **`env`** (对象)：服务器进程的环境变量。值可以使用 `$VAR_NAME` 或 `${VAR_NAME}` 语法引用环境变量。
- **`cwd`** (字符串)：用于 Stdio 传输的工作目录。
- **`timeout`** (数字)：请求超时时间（毫秒），默认值：600,000 毫秒（10 分钟）。
- **`trust`** (布尔值)：当为 `true` 时，绕过此服务器的所有工具调用确认，默认值：`false`。
- **`includeTools`** (字符串数组)：包含的来自此 MCP 服务器的工具名称列表。指定后，只有此处列出的工具才能从此服务器获得（白名单行为）。如果未指定，则服务器上的所有工具默认启用。
- **`excludeTools`** (字符串数组)：排除的来自此 MCP 服务器的工具名称列表。此处列出的工具将对模型不可用，即使服务器暴露了它们。**注意：** `excludeTools` 的优先级高于 `includeTools` — 如果一个工具同时出现在两个列表中，它将被排除。
- **`targetAudience`** (字符串)：在您尝试访问的受 IAP 保护的应用程序上允许列表中的 OAuth 客户端 ID。与 `authProviderType: 'service_account_impersonation'` 一起使用。
- **`targetServiceAccount`** (字符串)：要模拟的 Google Cloud 服务帐户的电子邮件地址。与 `authProviderType: 'service_account_impersonation'` 一起使用。

### 远程 MCP 服务器的 OAuth 支持

Gemini CLI 支持使用 SSE 或 HTTP 传输的远程 MCP 服务器的 OAuth 2.0 身份验证。这可以安全地访问需要身份验证的 MCP 服务器。

#### 自动 OAuth 发现

对于支持 OAuth 发现的服务器，您可以省略 OAuth 配置，让 CLI 自动发现：

```json
{
  "mcpServers": {
    "discoveredServer": {
      "url": "https://api.example.com/sse"
    }
  }
}
```

CLI 将自动：

- 检测服务器何时需要 OAuth 身份验证（401 响应）。
- 从服务器元数据发现 OAuth 端点。
- 如果支持，则执行动态客户端注册。
- 处理 OAuth 流程和令牌管理。

#### 身份验证流程

当连接到启用了 OAuth 的服务器时：

1.  **初始连接尝试** 因 401 未授权而失败。
2.  **OAuth 发现** 找到授权和令牌端点。
3.  **浏览器打开** 进行用户身份验证（需要本地浏览器访问）。
4.  **授权码** 被交换为访问令牌。
5.  **令牌被安全存储** 以备将来使用。
6.  **连接重试** 成功，使用有效的令牌。

#### 浏览器重定向要求

**重要提示：** OAuth 身份验证要求您的本地机器能够：

- 打开 Web 浏览器进行身份验证。
- 在 `http://localhost:7777/oauth/callback` 上接收重定向。

此功能在以下环境中不起作用：

- 没有浏览器访问权限的无头环境。
- 没有 X11 转发的远程 SSH 会话。
- 没有浏览器支持的容器化环境。

#### 管理 OAuth 身份验证

使用 `/mcp auth` 命令管理 OAuth 身份验证：

```bash
# 列出需要身份验证的服务器
/mcp auth

# 使用特定服务器进行身份验证
/mcp auth serverName

# 如果令牌过期，重新进行身份验证
/mcp auth serverName
```

#### OAuth 配置属性

- **`enabled`** (布尔值)：为此服务器启用 OAuth。
- **`clientId`** (字符串)：OAuth 客户端标识符（动态注册时可选）。
- **`clientSecret`** (字符串)：OAuth 客户端密钥（公共客户端可选）。
- **`authorizationUrl`** (字符串)：OAuth 授权端点（如果省略则自动发现）。
- **`tokenUrl`** (字符串)：OAuth 令牌端点（如果省略则自动发现）。
- **`scopes`** (字符串数组)：所需的 OAuth 范围。
- **`redirectUri`** (字符串)：自定义重定向 URI（默认为 `http://localhost:7777/oauth/callback`）。
- **`tokenParamName`** (字符串)：SSE URL 中令牌的查询参数名称。
- **`audiences`** (字符串数组)：令牌有效的受众群体。

#### 令牌管理

OAuth 令牌会自动：

- **安全存储在** `~/.gemini/mcp-oauth-tokens.json` 中。
- **在过期时刷新**（如果有刷新令牌可用）。
- **在每次连接尝试前进行验证**。
- **在无效或过期时被清理**。

#### 身份验证提供者类型

您可以使用 `authProviderType` 属性指定身份验证提供者类型：

- **`authProviderType`** (字符串)：指定身份验证提供者。可以是以下之一：
  - **`dynamic_discovery`** (默认)：CLI 将自动从服务器发现 OAuth 配置。
  - **`google_credentials`**：CLI 将使用 Google 应用程序默认凭据 (ADC) 对服务器进行身份验证。使用此提供者时，必须指定所需的范围。
  - **`service_account_impersonation`**：CLI 将模拟 Google Cloud 服务帐户以对服务器进行身份验证。这对于访问受 IAP 保护的服务（这是专门为 Cloud Run 服务设计的）很有用。

#### Google 凭据

```json
{
  "mcpServers": {
    "googleCloudServer": {
      "httpUrl": "https://my-gcp-service.run.app/mcp",
      "authProviderType": "google_credentials",
      "oauth": {
        "scopes": ["https://www.googleapis.com/auth/userinfo.email"]
      }
    }
  }
}
```

#### 服务帐户模拟

要使用服务帐户模拟对服务器进行身份验证，必须将 `authProviderType` 设置为 `service_account_impersonation` 并提供以下属性：

- **`targetAudience`** (字符串)：在您尝试访问的受 IAP 保护的应用程序上允许列表中的 OAuth 客户端 ID。
- **`targetServiceAccount`** (字符串)：要模拟的 Google Cloud 服务帐户的电子邮件地址。

CLI 将使用您本地的应用程序默认凭据 (ADC) 为指定的服务帐户和受众生成 OIDC ID 令牌。然后，此令牌将用于对 MCP 服务器进行身份验证。

#### 设置说明

1.  **[创建](https://cloud.google.com/iap/docs/oauth-client-creation)或使用现有的 OAuth 2.0 客户端 ID。** 要使用现有的 OAuth 2.0 客户端 ID，请按照[如何共享 OAuth 客户端](https://cloud.google.com/iap/docs/sharing-oauth-clients)中的步骤操作。
2.  **将 OAuth ID 添加到应用程序的[程序化访问](https://cloud.google.com/iap/docs/sharing-oauth-clients#programmatic_access)允许列表中。** 由于 Cloud Run 在 gcloud iap 中还不是受支持的资源类型，因此您必须在项目上允许列表该客户端 ID。
3.  **创建服务帐户。** [文档](https://cloud.google.com/iam/docs/service-accounts-create#creating)，[Cloud Console 链接](https://console.cloud.google.com/iam-admin/serviceaccounts)。
4.  **将服务帐户和用户都添加到 IAP 策略中**，可以在 Cloud Run 服务本身的“安全”选项卡中，也可以通过 gcloud。
5.  **授予将访问 MCP 服务器的所有用户和组**必要的权限以[模拟服务帐户](https://cloud.google.com/docs/authentication/use-service-account-impersonation)（例如 `roles/iam.serviceAccountTokenCreator`）。
6.  **[启用](https://console.cloud.google.com/apis/library/iamcredentials.googleapis.com)项目的 IAM 凭据 API**。

### 配置示例

#### Python MCP 服务器 (stdio)

```json
{
  "mcpServers": {
    "pythonTools": {
      "command": "python",
      "args": ["-m", "my_mcp_server", "--port", "8080"],
      "cwd": "./mcp-servers/python",
      "env": {
        "DATABASE_URL": "$DB_CONNECTION_STRING",
        "API_KEY": "${EXTERNAL_API_KEY}"
      },
      "timeout": 15000
    }
  }
}
```

#### Node.js MCP 服务器 (stdio)

```json
{
  "mcpServers": {
    "nodeServer": {
      "command": "node",
      "args": ["dist/server.js", "--verbose"],
      "cwd": "./mcp-servers/node",
      "trust": true
    }
  }
}
```

#### 基于 Docker 的 MCP 服务器

```json
{
  "mcpServers": {
    "dockerizedServer": {
      "command": "docker",
      "args": [
        "run",
        "-i",
        "--rm",
        "-e",
        "API_KEY",
        "-v",
        "${PWD}:/workspace",
        "my-mcp-server:latest"
      ],
      "env": {
        "API_KEY": "$EXTERNAL_SERVICE_TOKEN"
      }
    }
  }
}
```

#### 基于 HTTP 的 MCP 服务器

```json
{
  "mcpServers": {
    "httpServer": {
      "httpUrl": "http://localhost:3000/mcp",
      "timeout": 5000
    }
  }
}
```

#### 带有自定义头部的基于 HTTP 的 MCP 服务器

```json
{
  "mcpServers": {
    "httpServerWithAuth": {
      "httpUrl": "http://localhost:3000/mcp",
      "headers": {
        "Authorization": "Bearer your-api-token",
        "X-Custom-Header": "custom-value",
        "Content-Type": "application/json"
      },
      "timeout": 5000
    }
  }
}
```

#### 带有工具过滤的 MCP 服务器

```json
{
  "mcpServers": {
    "filteredServer": {
      "command": "python",
      "args": ["-m", "my_mcp_server"],
      "includeTools": ["safe_tool", "file_reader", "data_processor"],
      // "excludeTools": ["dangerous_tool", "file_deleter"],
      "timeout": 30000
    }
  }
}
```

#### 带有 SA 模拟的 SSE MCP 服务器

```json
{
  "mcpServers": {
    "myIapProtectedServer": {
      "url": "https://my-iap-service.run.app/sse",
      "authProviderType": "service_account_impersonation",
      "targetAudience": "YOUR_IAP_CLIENT_ID.apps.googleusercontent.com",
      "targetServiceAccount": "your-sa@your-project.iam.gserviceaccount.com"
    }
  }
}
```

## 发现过程深入解析

当 Gemini CLI 启动时，它通过以下详细过程执行 MCP 服务器发现：

### 1. 服务器迭代和连接

对于 `mcpServers` 中配置的每个服务器：

1.  **状态跟踪开始：** 服务器状态设置为 `CONNECTING`。
2.  **传输选择：** 基于配置属性：
    - `httpUrl` → `StreamableHTTPClientTransport`
    - `url` → `SSEClientTransport`
    - `command` → `StdioClientTransport`
3.  **连接建立：** MCP 客户端尝试使用配置的超时时间进行连接。
4.  **错误处理：** 连接失败会被记录，服务器状态设置为 `DISCONNECTED`。

### 2. 工具发现

连接成功后：

1.  **工具列表：** 客户端调用 MCP 服务器的工具列表端点。
2.  **模式验证：** 验证每个工具的函数声明。
3.  **工具过滤：** 根据 `includeTools` 和 `excludeTools` 配置过滤工具。
4.  **名称清理：** 清理工具名称以满足 Gemini API 要求：
    - 无效字符（非字母数字、下划线、点、连字符）被替换为下划线。
    - 超过 63 个字符的名称将被截断并用中间替换符（`___`）替换。

### 3. 冲突解决

当多个服务器暴露同名工具时：

1.  **首次注册获胜：** 首次注册工具名称的服务器获得未加前缀的名称。
2.  **自动添加前缀：** 后续服务器获得带前缀的名称：`serverName__toolName`。
3.  **注册表跟踪：** 工具注册表维护服务器名称与其工具之间的映射。

### 4. 模式处理

工具参数模式会进行清理以确保与 Gemini API 兼容：

- **`$schema` 属性** 被移除。
- **`additionalProperties`** 被剥离。
- **带有 `default` 的 `anyOf`** 会移除其默认值（Vertex AI 兼容性）。
- **递归处理** 应用于嵌套模式。

### 5. 连接管理

发现完成后：

- **持久连接：** 成功注册工具的服务器保持其连接。
- **清理：** 未提供可用工具的服务器会关闭其连接。
- **状态更新：** 最终服务器状态设置为 `CONNECTED` 或 `DISCONNECTED`。

## 工具执行流程

当 Gemini 模型决定使用 MCP 工具时，会发生以下执行流程：

### 1. 工具调用

模型生成一个包含以下内容的 `FunctionCall`：

- **工具名称：** 注册的名称（可能带前缀）。
- **参数：** 与工具参数模式匹配的 JSON 对象。

### 2. 确认过程

每个 `DiscoveredMCPTool` 都实现了复杂的确认逻辑：

#### 基于信任的绕过

```typescript
if (this.trust) {
  return false; // 无需确认
}
```

#### 动态允许列表

系统维护内部允许列表用于：

- **服务器级别：** `serverName` → 此服务器的所有工具都受信任。
- **工具级别：** `serverName.toolName` → 此特定工具受信任。

#### 用户选择处理

当需要确认时，用户可以选择：

- **仅此一次：** 仅本次执行。
- **始终允许此工具：** 添加到工具级允许列表。
- **始终允许此服务器：** 添加到服务器级允许列表。
- **取消：** 中止执行。

### 3. 执行

确认后（或信任绕过）：

1.  **参数准备：** 根据工具的模式验证参数。
2.  **MCP 调用：** 底层的 `CallableTool` 使用以下方式调用服务器：
   ```typescript
   const functionCalls = [
     {
       name: this.serverToolName, // 原始服务器工具名称
       args: params,
     },
   ];
   ```
3.  **响应处理：** 结果被格式化为 LLM 上下文和用户显示。

### 4. 响应处理

执行结果包含：

- **`llmContent`：** 用于语言模型上下文的原始响应部分。
- **`returnDisplay`：** 用于用户显示的格式化输出（通常是 Markdown 代码块中的 JSON）。

## 如何与 MCP 服务器交互

### 使用 `/mcp` 命令

`/mcp` 命令提供了关于您的 MCP 服务器设置的全面信息：

```bash
/mcp
```

这将显示：

- **服务器列表：** 所有配置的 MCP 服务器。
- **连接状态：** `CONNECTED`、`CONNECTING` 或 `DISCONNECTED`。
- **服务器详情：** 配置摘要（排除敏感数据）。
- **可用工具：** 来自每个服务器的工具列表及其描述。
- **发现状态：** 整体发现过程状态。

### `/mcp` 输出示例

```
MCP 服务器状态：

📡 pythonTools (已连接)
  命令：python -m my_mcp_server --port 8080
  工作目录：./mcp-servers/python
  超时：15000 毫秒
  工具：calculate_sum, file_analyzer, data_processor

🔌 nodeServer (已断开连接)
  命令：node dist/server.js --verbose
  错误：连接被拒绝

🐳 dockerizedServer (已连接)
  命令：docker run -i --rm -e API_KEY my-mcp-server:latest
  工具：docker__deploy, docker__status

发现状态：已完成
```

### 工具使用

一旦发现，MCP 工具对 Gemini 模型来说就像内置工具一样可用。模型将自动：

1.  **根据您的请求选择合适的工具**。
2.  **显示确认对话框**（除非服务器受信任）。
3.  **使用适当的参数执行工具**。
4.  **以用户友好的格式显示结果**。

## 状态监控和故障排除

### 连接状态

MCP 集成跟踪几种状态：

#### 服务器状态 (`MCPServerStatus`)

- **`DISCONNECTED`：** 服务器未连接或出现错误。
- **`CONNECTING`：** 连接尝试进行中。
- **`CONNECTED`：** 服务器已连接并准备就绪。

#### 发现状态 (`MCPDiscoveryState`)

- **`NOT_STARTED`：** 发现尚未开始。
- **`IN_PROGRESS`：** 当前正在发现服务器。
- **`COMPLETED`：** 发现完成（可能有错误，也可能没有）。

### 常见问题及解决方案

#### 服务器无法连接

**症状：** 服务器显示 `DISCONNECTED` 状态。

**故障排除：**

1.  **检查配置：** 验证 `command`、`args` 和 `cwd` 是否正确。
2.  **手动测试：** 直接运行服务器命令以确保其工作。
3.  **检查依赖项：** 确保所有必需的包都已安装。
4.  **查看日志：** 在 CLI 输出中查找错误消息。
5.  **验证权限：** 确保 CLI 可以执行服务器命令。

#### 未发现任何工具

**症状：** 服务器已连接但无可用工具。

**故障排除：**

1.  **验证工具注册：** 确保您的服务器确实注册了工具。
2.  **检查 MCP 协议：** 确认您的服务器是否正确实现了 MCP 工具列表。
3.  **查看服务器日志：** 检查 stderr 输出以查找服务器端错误。
4.  **测试工具列表：** 手动测试服务器的工具发现端点。

#### 工具未执行

**症状：** 工具已发现但在执行期间失败。

**故障排除：**

1.  **参数验证：** 确保您的工具接受预期的参数。
2.  **模式兼容性：** 验证您的输入模式是否为有效的 JSON 模式。
3.  **错误处理：** 检查您的工具是否抛出了未处理的异常。
4.  **超时问题：** 考虑增加 `timeout` 设置。

#### 沙盒兼容性

**症状：** 启用沙盒时，MCP 服务器失败。

**解决方案：**

1.  **基于 Docker 的服务器：** 使用包含所有依赖项的 Docker 容器。
2.  **路径可访问性：** 确保沙盒中可访问服务器可执行文件。
3.  **网络访问：** 配置沙盒以允许必要的网络连接。
4.  **环境变量：** 验证所需的环境变量已传递。

### 调试提示

1.  **启用调试模式：** 使用 `--debug` 运行 CLI 以获取详细输出。
2.  **检查 stderr：** MCP 服务器的 stderr 被捕获并记录（INFO 消息被过滤）。
3.  **测试隔离：** 在集成之前独立测试您的 MCP 服务器。
4.  **增量设置：** 在添加复杂功能之前从简单工具开始。
5.  **频繁使用 `/mcp`：** 在开发过程中监控服务器状态。

## 重要说明

### 安全注意事项

- **信任设置：** `trust` 选项会绕过所有确认对话框。请谨慎使用，仅用于您完全控制的服务器。
- **访问令牌：** 配置包含 API 密钥或令牌的环境变量时要具有安全意识。
- **沙盒兼容性：** 使用沙盒时，确保 MCP 服务器在沙盒环境中可用。
- **私有数据：** 使用范围广泛的人访问令牌可能导致存储库之间的信息泄露。

### 性能和资源管理

- **连接持久性：** CLI 与成功注册工具的服务器保持持久连接。
- **自动清理：** 与未提供任何工具的服务器的连接会自动关闭。
- **超时管理：** 根据服务器的响应特性配置适当的超时时间。
- **资源监控：** MCP 服务器作为单独的进程运行，消耗系统资源。

### 模式兼容性

- **属性剥离：** 系统会自动移除某些模式属性（`$schema`、`additionalProperties`）以确保与 Gemini API 的兼容性。
- **名称清理：** 工具名称会自动清理以满足 API 要求。
- **冲突解决：** 服务器之间的工具名称冲突通过自动添加前缀解决。

这种全面的集成使 MCP 服务器成为扩展 Gemini CLI 功能的强大方式，同时保持安全性、可靠性和易用性。

## 从工具返回丰富内容

MCP 工具不仅限于返回简单文本。您可以在单个工具响应中返回丰富的、多部分内容，包括文本、图像、音频和其他二进制数据。这允许您构建强大的工具，可以在单次交互中向模型提供多样化信息。

从工具返回的所有数据都会被处理并作为其下一次生成的上下文发送给模型，使其能够推理或总结所提供的信息。

### 工作原理

要返回丰富内容，您的工具响应必须遵守 MCP 规范中的 [`CallToolResult`](https://modelcontextprotocol.io/specification/2025-06-18/server/tools#tool-result)。结果的 `content` 字段应是一个 `ContentBlock` 对象数组。Gemini CLI 将正确处理此数组，将文本与二进制数据分离并打包给模型。

您可以在 `content` 数组中混合和匹配不同的内容块类型。支持的块类型包括：

- `text`
- `image`
- `audio`
- `resource`（嵌入内容）
- `resource_link`

### 示例：返回文本和图像

以下是来自 MCP 工具的有效 JSON 响应示例，该响应同时返回了文本描述和图像：

```json
{
  "content": [
    {
      "type": "text",
      "text": "这是您请求的徽标。"
    },
    {
      "type": "image",
      "data": "BASE64 编码的图像数据在此",
      "mimeType": "image/png"
    },
    {
      "type": "text",
      "text": "该徽标创建于 2025 年。"
    }
  ]
}
```

当 Gemini CLI 收到此响应时，它将：

1.  提取所有文本并将其合并为模型的单个 `functionResponse` 部分。
2.  将图像数据作为单独的 `inlineData` 部分呈现。
3.  在 CLI 中提供简洁、用户友好的摘要，指示已收到文本和图像。

这使您能够构建复杂的工具，为 Gemini 模型提供丰富的、多模态上下文。

## MCP 提示作为斜杠命令

除了工具之外，MCP 服务器还可以暴露预定义的提示，这些提示可以在 Gemini CLI 中作为斜杠命令执行。这允许您为可以按名称轻松调用的常见或复杂查询创建快捷方式。

### 在服务器上定义提示

这是一个定义提示的 stdio MCP 服务器小示例：

```ts
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import { z } from 'zod';

const server = new McpServer({
  name: 'prompt-server',
  version: '1.0.0',
});

server.registerPrompt(
  'poem-writer',
  {
    title: '诗歌编写器',
    description: '写一首优美的俳句',
    argsSchema: { title: z.string(), mood: z.string().optional() },
  },
  ({ title, mood }) => ({
    messages: [
      {
        role: 'user',
        content: {
          type: 'text',
          text: `写一首俳句${mood ? `，基调为 ${mood}` : ''}，标题是 ${title}。注意，俳句的结构是 5 音节、7 音节、5 音节。`,
        },
      },
    ],
  }),
);

const transport = new StdioServerTransport();
await server.connect(transport);
```

这可以在 `settings.json` 中的 `mcpServers` 下包含：

```json
{
  "mcpServers": {
    "nodeServer": {
      "command": "node",
      "args": ["filename.ts"]
    }
  }
}
```

### 调用提示

一旦发现提示，您可以使用其名称作为斜杠命令来调用它。CLI 将自动处理参数解析。

```bash
/poem-writer --title="Gemini CLI" --mood="reverent"
```

或者，使用位置参数：

```bash
/poem-writer "Gemini CLI" reverent
```

当您运行此命令时，Gemini CLI 会在 MCP 服务器上执行 `prompts/get` 方法并提供参数。服务器负责将参数代入提示模板并返回最终提示文本。然后，CLI 将此提示发送给模型执行。这为自动化和共享常见工作流提供了一种便捷的方式。

## 使用 `gemini mcp` 管理 MCP 服务器

虽然您始终可以通过手动编辑 `settings.json` 文件来配置 MCP 服务器，但 Gemini CLI 提供了一组便捷的命令来以编程方式管理您的服务器配置。这些命令简化了添加、列出和删除 MCP 服务器的过程，无需直接编辑 JSON 文件。

### 添加服务器 (`gemini mcp add`)

`add` 命令在您的 `settings.json` 中配置一个新的 MCP 服务器。根据范围 (`-s, --scope`)，它将添加到用户配置 `~/.gemini/settings.json` 或项目配置 `.gemini/settings.json` 文件中。

**命令：**

```bash
gemini mcp add [选项] <名称> <命令或Url> [参数...]
```

- `<名称>`：服务器的唯一名称。
- `<命令或Url>`：要执行的命令（用于 `stdio`）或 URL（用于 `http`/`sse`）。
- `[参数...]`：用于 `stdio` 命令的可选参数。

**选项（标志）：**

- `-s, --scope`：配置范围（用户或项目）。[默认值："project"]
- `-t, --transport`：传输类型（stdio, sse, http）。[默认值："stdio"]
- `-e, --env`：设置环境变量（例如 -e KEY=value）。
- `-H, --header`：为 SSE 和 HTTP 传输设置 HTTP 头部（例如 -H "X-Api-Key: abc123" -H "Authorization: Bearer abc123"）。
- `--timeout`：设置连接超时（毫秒）。
- `--trust`：信任服务器（绕过所有工具调用确认提示）。
- `--description`：设置服务器的描述。
- `--include-tools`：要包含的工具的逗号分隔列表。
- `--exclude-tools`：要排除的工具的逗号分隔列表。

#### 添加 stdio 服务器

这是运行本地服务器的默认传输方式。

```bash
# 基本语法
gemini mcp add [选项] <名称> <命令> [参数...]

# 示例：添加本地服务器
gemini mcp add -e API_KEY=123 -e DEBUG=true my-stdio-server /path/to/server arg1 arg2 arg3

# 示例：添加本地 Python 服务器
gemini mcp add python-server python server.py -- --server-arg my-value
```

#### 添加 HTTP 服务器

此传输用于使用可流式 HTTP 传输的服务器。

```bash
# 基本语法
gemini mcp add --transport http <名称> <url>

# 示例：添加 HTTP 服务器
gemini mcp add --transport http http-server https://api.example.com/mcp/

# 示例：添加带有身份验证头部的 HTTP 服务器
gemini mcp add --transport http --header "Authorization: Bearer abc123" secure-http https://api.example.com/mcp/
```

#### 添加 SSE 服务器

此传输用于使用服务器发送事件 (SSE) 的服务器。

```bash
# 基本语法
gemini mcp add --transport sse <名称> <url>

# 示例：添加 SSE 服务器
gemini mcp add --transport sse sse-server https://api.example.com/sse/

# 示例：添加带有身份验证头部的 SSE 服务器
gemini mcp add --transport sse --header "Authorization: Bearer abc123" secure-sse https://api.example.com/sse/
```

### 列出服务器 (`gemini mcp list`)

要查看当前配置的所有 MCP 服务器，请使用 `list` 命令。它显示每个服务器的名称、配置详情和连接状态。此命令没有标志。

**命令：**

```bash
gemini mcp list
```

**示例输出：**

```sh
✓ stdio-server: 命令：python3 server.py (stdio) - 已连接
✓ http-server: https://api.example.com/mcp (http) - 已连接
✗ sse-server: https://api.example.com/sse (sse) - 已断开连接
```

### 移除服务器 (`gemini mcp remove`)

要从配置中删除服务器，请使用 `remove` 命令和服务器名称。

**命令：**

```bash
gemini mcp remove <名称>
```

**选项（标志）：**

- `-s, --scope`：配置范围（用户或项目）。[默认值："project"]

**示例：**

```bash
gemini mcp remove my-server
```

这将根据范围 (`-s, --scope`) 从相应的 `settings.json` 文件中的 `mcpServers` 对象查找并删除 "my-server" 条目。

## 指令

Gemini CLI 支持 [MCP 服务器指令](https://modelcontextprotocol.io/specification/2025-06-18/schema#initializeresult)，这些指令将附加到系统指令中。