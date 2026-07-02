# FamilyCopilot

面向小学生及其家庭的学习管理平台。提供 AI 助手、作业管理、考试管理、时间安排和家庭协调五大功能，支持手机和电脑访问。

- 前端：React + TypeScript + Vite（响应式）
- 后端：FastAPI + SQLAlchemy + Alembic + PostgreSQL
- 缓存：Redis（限流 + 刷新令牌黑名单）
- 认证链路：React → Microsoft Entra External ID → FastAPI → JWT
- 部署：Azure Container Apps（可一键脚本部署）

## 目录结构

- `backend/` — FastAPI 后端服务
- `frontend/` — React 前端应用
- `deploy/` — Azure 部署与清理脚本
- `docker-compose.yml` — 本地一键启动（前端 + 后端 + PostgreSQL + Redis）
- `AZURE_DEPLOYMENT_ZH.md` — 中文 Azure 部署文档
- `AZURE_RESOURCES_ZH.md` — Azure 资源清单

## 快速开始（本地）

```powershell
# 在仓库根目录
Copy-Item .env.example .env
docker compose up --build
```

- 前端：http://localhost:8080
- 后端 API 文档：http://localhost:8000/docs

---

## 用户使用流程

### 角色

- 学生（Student）：管理自己的资料、作业、考试、日程、AI 对话
- 家长（Guardian）：管理自身信息，并对已绑定的孩子派任务、查看周报
- 管理员（Admin）：用户管理与运维

### 一、首次使用：注册 + 邮箱验证

```mermaid
flowchart TD
  A[打开前端网址] --> B[点击注册]
  B --> C[填写用户名 + 密码 + 邮箱]
  C --> D[Entra 发送验证邮件]
  D --> E[去邮箱点击验证链接]
  E --> F[验证成功, 账户激活]
  F --> G[自动登录, 进入首页]
```

1. 打开前端地址。
2. 选择注册，输入用户名、密码、邮箱。
3. 系统（Entra）发送验证邮件。
4. 用户点击邮件中的验证链接完成邮箱验证。
5. 验证通过后账户激活，随后即可登录。

> 注意：开发模式（`ENTRA_DEV_BYPASS=true`）下只需输入用户名即可进入，便于联调。
> 要启用真实的「注册 + 邮箱验证」，需配置 Microsoft Entra External ID（见 `AZURE_DEPLOYMENT_ZH.md`）。

### 二、日常使用：登录

```mermaid
flowchart TD
  A[打开网站] --> B[输入用户名密码登录]
  B --> C[Entra 校验身份]
  C --> D[后端签发应用令牌 JWT]
  D --> E[进入个人首页 Dashboard]
```

登录后令牌自动保存，过期时前端会用 refresh token 自动续期，无需反复登录。

### 三、登录后的核心功能

| 模块 | 用户能做什么 |
|------|------------|
| 🏠 首页 Dashboard | 查看所有功能入口与欢迎信息 |
| 👤 个人信息 | 填写年龄/性别/职业；学生还需填年级、学校 |
| 🤖 AI 助手 | 提问学习问题，让 AI 拆解作业、制定学习计划 |
| 📚 作业管理 | 新建作业、设置截止日期/优先级、标记完成、删除 |
| 📝 考试管理 | 登记考试、记录成绩、查看成绩趋势 |
| 📅 时间安排 | 安排学习/家庭/休息时间块，自动检测时间冲突 |
| 👨‍👩‍👧 家庭协调 | 家长给孩子派任务、添加评论、查看家庭关联 |

### 四、典型场景

学生「Tom」的一天：

1. 登录进入首页。
2. 「作业管理」→ 新建今天的数学作业，设今晚 8 点截止。
3. 「AI 助手」→ 问「帮我安排今天的作业时间」，获取学习计划建议。
4. 「时间安排」→ 把学习时间块加入日历，系统提示是否与已有安排冲突。
5. 考试后在「考试管理」录入成绩，查看最近几次成绩趋势。

家长视角：

1. 用家长账号登录。
2. 「家庭协调」→ 给孩子派任务（如「检查作业完成情况」）。
3. 在任务下留言评论。
4. 按授权范围查看孩子的学习数据与周报。

### 五、退出

点击右上角 Logout，令牌被撤销并返回登录页。

---

## 相关文档

- 后端说明：[backend/README.md](backend/README.md)
- 前端说明：[frontend/README.md](frontend/README.md)
- Azure 部署：[AZURE_DEPLOYMENT_ZH.md](AZURE_DEPLOYMENT_ZH.md)
- Azure 资源清单：[AZURE_RESOURCES_ZH.md](AZURE_RESOURCES_ZH.md)
