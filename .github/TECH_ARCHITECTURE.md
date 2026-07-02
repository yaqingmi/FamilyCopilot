# FamilyCopilot 技术架构文档

## 1. 文档目标
本架构文档用于指导 FamilyCopilot 的技术设计与落地实现，满足以下核心要求：
- 前后端分离，模块高内聚低耦合。
- 后端采用 Python（FastAPI）。
- 前端采用 React，支持手机与电脑访问。
- 认证体系参考链路：React -> Microsoft Entra External ID -> FastAPI Backend -> JWT。
- 可部署到 Azure 云资源。

## 2. 总体架构

### 2.1 参考链路
Frontend (React)
-> Microsoft Entra External ID
-> FastAPI Backend
-> JWT

### 2.2 架构说明
- React 负责 UI、路由、状态管理与 API 调用，不直接持久化业务数据。
- Microsoft Entra External ID 负责身份认证、注册流程、邮箱验证、登录会话。
- FastAPI 负责业务能力（AI 助手、作业、考试、排期、家庭协同、个人信息），并做权限校验。
- FastAPI 在验证 Entra 身份令牌后签发业务侧 JWT（短期 Access Token + 长期 Refresh Token），用于统一业务 API 鉴权与权限模型。

## 3. 逻辑架构图
```mermaid
flowchart TD
  A[React Web App\nDesktop + Mobile Browser] --> B[Microsoft Entra External ID\nOIDC / OAuth2]
  B --> C[FastAPI Backend\nAuth Gateway + Domain APIs]
  C --> D[(PostgreSQL)]
  C --> E[(Redis)]
  C --> F[Azure OpenAI / LLM Service]
  C --> G[Email Service\nACS or SendGrid]
  C --> H[Azure Blob Storage]
  C --> I[Application Insights + Monitor]

  C --> J[JWT Issuer\nAccess + Refresh]
  J --> A
```

## 4. 组件职责拆分

### 4.1 Frontend (React)
- 技术建议：React + TypeScript + Vite + React Router + TanStack Query。
- 职责：
  - 登录注册引导（跳转 Entra 流程）。
  - API 调用与错误处理。
  - 响应式布局（手机/桌面）。
  - 页面模块：AI 助手、作业管理、考试管理、时间安排、家庭协调、个人信息中心。
- 安全要求：
  - Token 存储优先 HttpOnly Cookie（由后端下发）。
  - 不在前端存储敏感密钥。

### 4.2 Identity Layer (Microsoft Entra External ID)
- 职责：
  - 注册、登录、登出、找回密码。
  - 首次注册邮箱验证。
  - 统一身份标识（sub/oid）。
- 与产品需求映射：
  - 注册时额外采集 username（作为应用内唯一字段），并在后端业务库保存。
  - 邮箱验证完成前账户不可用于业务登录。

### 4.3 Backend (FastAPI)
- 按领域分层（高内聚低耦合）：
  - auth-service：身份桥接、令牌签发、会话控制。
  - profile-service：个人信息（年龄、性别、职业、年级、学校）。
  - homework-service：作业任务生命周期。
  - exam-service：考试计划与结果。
  - schedule-service：日程编排与提醒。
  - family-service：家庭成员关系与协作权限。
  - ai-service：AI 助手会话与提示词编排。
- 横切层：
  - RBAC/ABAC 权限校验。
  - 审计日志与可观测性。
  - 统一异常与错误码。

### 4.4 Data Layer
- PostgreSQL：主业务数据。
- Redis：会话缓存、限流计数、短期任务队列。
- Blob Storage：附件和静态资源。

## 5. 认证与授权设计

### 5.1 Token 策略
- 外部身份令牌：Entra ID Token / Access Token（用于身份证明）。
- 内部业务令牌：FastAPI JWT（用于业务 API 鉴权）。
- 推荐 TTL：
  - Access Token：15-30 分钟。
  - Refresh Token：7-30 天（可撤销、轮换）。

### 5.2 登录时序
```mermaid
sequenceDiagram
  participant U as User
  participant FE as React
  participant IDP as Entra External ID
  participant BE as FastAPI

  U->>FE: Click Login
  FE->>IDP: OIDC Authorization Request
  IDP-->>FE: ID Token / Access Token
  FE->>BE: POST /auth/exchange (Entra token)
  BE->>BE: Validate token (issuer/audience/jwks)
  BE->>BE: Upsert local user/profile mapping
  BE-->>FE: App JWT (access+refresh)
  FE->>BE: Call domain APIs with app access token
```

### 5.3 注册与邮箱验证时序
```mermaid
sequenceDiagram
  participant U as User
  participant FE as React
  participant IDP as Entra External ID
  participant BE as FastAPI

  U->>FE: Register(username,password,email)
  FE->>IDP: Sign-up request
  IDP->>U: Send verification email
  U->>IDP: Verify email link/code
  IDP-->>FE: Verification success + login token
  FE->>BE: POST /auth/exchange
  BE->>BE: Create user profile (username unique)
  BE-->>FE: App JWT
```

## 6. 业务模块架构

### 6.1 模块边界
- AI 助手：仅通过 ai-service 暴露能力，不直接访问其他领域表。
- 作业管理：homework-service 只关心任务数据与状态流转。
- 考试管理：exam-service 独立维护考试计划与成绩。
- 时间安排：schedule-service 维护时间冲突检测和提醒。
- 家庭协调：family-service 管理家庭成员关系、可见范围、协作记录。
- 个人信息：profile-service 统一管理用户基础信息；学生扩展字段在同一聚合内。

### 6.2 关键 API 分组示例
- /auth/*
- /profiles/*
- /homework/*
- /exams/*
- /schedules/*
- /family/*
- /ai/*

## 7. Azure 部署架构
```mermaid
flowchart LR
  A[User Browser] --> B[Azure Front Door]
  B --> C[Static Web App / App Service Frontend]
  B --> D[App Service / Container Apps - FastAPI]

  D --> E[Azure Database for PostgreSQL]
  D --> F[Azure Cache for Redis]
  D --> G[Azure Blob Storage]
  D --> H[Azure Key Vault]
  D --> I[Azure OpenAI]
  D --> J[Azure Monitor + App Insights]

  C --> K[Microsoft Entra External ID]
  D --> K
```

### 7.1 资源建议
- 入口：Azure Front Door（全局加速、WAF）。
- 前端：Azure Static Web Apps 或 App Service。
- 后端：Azure App Service 或 Azure Container Apps。
- 数据：Azure Database for PostgreSQL。
- 缓存：Azure Cache for Redis。
- 机密：Azure Key Vault。
- 监控：Application Insights + Azure Monitor。

## 8. 安全架构
- 全链路 HTTPS/TLS。
- JWT 签名算法推荐 RS256，密钥托管于 Key Vault。
- Refresh Token 轮换与黑名单撤销。
- 敏感操作审计：登录、权限变更、个人信息修改。
- 限流与防刷：按 IP、账户、设备多维控制。
- 对未成年人数据执行最小化存储策略与访问隔离。

## 9. 可用性与扩展性
- 无状态 FastAPI 实例，支持水平扩容。
- 读多写少场景可引入只读副本。
- AI 服务故障时降级到非 AI 功能，保证核心业务可用。
- 关键任务（邮件、提醒）异步化处理，避免阻塞主请求。

## 10. 开发与发布建议
- CI/CD：GitHub Actions 或 Azure DevOps。
- 环境分层：dev / test / staging / prod。
- 发布策略：蓝绿或金丝雀发布。
- 自动化质量门禁：
  - Backend：pytest + mypy + ruff。
  - Frontend：unit test + e2e + lint。

## 11. 技术选型基线
- Frontend：React + TypeScript
- Identity：Microsoft Entra External ID
- Backend：FastAPI (Python)
- Token：JWT（应用侧）
- Database：PostgreSQL
- Cache：Redis
- Cloud：Azure

## 12. 验收标准（架构层）
- 架构符合 React -> Entra External ID -> FastAPI -> JWT 认证链路。
- 前后端可独立部署、独立扩展。
- 注册/登录/邮箱验证全流程可用。
- 五大业务模块 API 可用且权限隔离有效。
- 手机与桌面浏览器均可访问并完成核心流程。
- 生产环境可在 Azure 落地并具备监控、日志、告警能力。
