# FamilyCopilot 接口清单文档

## 1. 文档说明
本文档定义 FamilyCopilot Phase 1 的后端 API 清单，覆盖：
- 认证与用户体系
- 个人信息
- AI 助手
- 作业管理
- 考试管理
- 时间安排
- 家庭协调

技术基线：FastAPI + REST + JSON，鉴权采用应用侧 JWT（由 /auth/exchange 签发）。

## 2. 通用规范

### 2.1 Base URL
- Dev: /api/v1
- Prod: /api/v1

### 2.2 认证头
- 受保护接口需携带：Authorization: Bearer <access_token>

### 2.3 通用请求头
- Content-Type: application/json
- X-Request-Id: <uuid> (可选，建议)

### 2.4 通用响应结构
成功：
```json
{
  "code": "OK",
  "message": "success",
  "data": {}
}
```

失败：
```json
{
  "code": "VALIDATION_ERROR",
  "message": "Invalid input",
  "details": [
    {
      "field": "email",
      "reason": "invalid format"
    }
  ],
  "request_id": "b2f7c5cc-6d2c-4de4-a237-653ca9e9c6a5"
}
```

### 2.5 分页规范
请求参数：
- page: 默认 1
- page_size: 默认 20，最大 100

分页响应示例：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "items": [],
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 125,
      "total_pages": 7
    }
  }
}
```

### 2.6 时间与时区
- 所有时间字段采用 ISO-8601，UTC 存储。
- 前端展示时按用户时区转换。

## 3. 鉴权与账户接口 (/auth)

### 3.1 使用 Entra 令牌换取应用 JWT
- POST /auth/exchange
- Auth: Public

请求：
```json
{
  "entra_id_token": "<id_token>",
  "entra_access_token": "<access_token>",
  "username": "tom_student"
}
```

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "access_token": "<app_jwt_access>",
    "refresh_token": "<app_jwt_refresh>",
    "token_type": "Bearer",
    "expires_in": 1800,
    "user": {
      "user_id": "usr_123",
      "role": "student",
      "email_verified": true
    }
  }
}
```

### 3.2 刷新访问令牌
- POST /auth/refresh
- Auth: Public (refresh token required)

请求：
```json
{
  "refresh_token": "<app_jwt_refresh>"
}
```

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "access_token": "<new_access>",
    "refresh_token": "<new_refresh>",
    "expires_in": 1800
  }
}
```

### 3.3 登出
- POST /auth/logout
- Auth: Required

请求：
```json
{
  "refresh_token": "<optional_refresh_token_to_revoke>"
}
```

响应：
```json
{
  "code": "OK",
  "message": "logged out",
  "data": null
}
```

### 3.4 获取当前登录用户
- GET /auth/me
- Auth: Required

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "user_id": "usr_123",
    "username": "tom_student",
    "email": "tom@example.com",
    "role": "student",
    "email_verified": true
  }
}
```

## 4. 个人信息接口 (/profiles)

### 4.1 获取当前用户个人信息
- GET /profiles/me
- Auth: Required

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "user_id": "usr_123",
    "age": 10,
    "gender": "male",
    "occupation": "student",
    "grade": "Grade 4",
    "school": "Green Lake Primary School"
  }
}
```

### 4.2 更新当前用户个人信息
- PUT /profiles/me
- Auth: Required

请求：
```json
{
  "age": 11,
  "gender": "male",
  "occupation": "student",
  "grade": "Grade 5",
  "school": "Green Lake Primary School"
}
```

响应：
```json
{
  "code": "OK",
  "message": "profile updated",
  "data": {
    "updated": true
  }
}
```

## 5. AI 助手接口 (/ai)

### 5.1 创建会话
- POST /ai/conversations
- Auth: Required

请求：
```json
{
  "title": "Math Homework Help"
}
```

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "conversation_id": "conv_001",
    "title": "Math Homework Help",
    "created_at": "2026-06-13T08:00:00Z"
  }
}
```

### 5.2 发送消息并获取 AI 回复
- POST /ai/conversations/{conversation_id}/messages
- Auth: Required

请求：
```json
{
  "message": "Help me plan my homework for today",
  "context": {
    "grade": "Grade 4",
    "timezone": "Asia/Shanghai"
  }
}
```

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "message_id": "msg_101",
    "assistant_reply": "Sure! Let's split your homework into 3 short sessions...",
    "safety_filtered": false,
    "created_at": "2026-06-13T08:02:00Z"
  }
}
```

### 5.3 获取会话历史
- GET /ai/conversations/{conversation_id}/messages?page=1&page_size=20
- Auth: Required

## 6. 作业管理接口 (/homework)

### 6.1 创建作业
- POST /homework/tasks
- Auth: Required

请求：
```json
{
  "title": "Math Worksheet 5",
  "subject": "Math",
  "due_date": "2026-06-15T12:00:00Z",
  "priority": "high",
  "status": "not_started"
}
```

响应：
```json
{
  "code": "OK",
  "message": "task created",
  "data": {
    "task_id": "hw_001"
  }
}
```

### 6.2 作业列表
- GET /homework/tasks?page=1&page_size=20&subject=Math&status=in_progress&sort=due_date
- Auth: Required

### 6.3 作业详情
- GET /homework/tasks/{task_id}
- Auth: Required

### 6.4 更新作业
- PUT /homework/tasks/{task_id}
- Auth: Required

### 6.5 更新作业状态
- PATCH /homework/tasks/{task_id}/status
- Auth: Required

请求：
```json
{
  "status": "completed"
}
```

### 6.6 删除作业
- DELETE /homework/tasks/{task_id}
- Auth: Required

## 7. 考试管理接口 (/exams)

### 7.1 创建考试
- POST /exams
- Auth: Required

请求：
```json
{
  "subject": "English",
  "exam_date": "2026-07-01T01:00:00Z",
  "scope": "Unit 1-4",
  "target_score": 95
}
```

### 7.2 考试列表
- GET /exams?page=1&page_size=20&subject=English
- Auth: Required

### 7.3 更新考试信息
- PUT /exams/{exam_id}
- Auth: Required

### 7.4 记录考试结果
- POST /exams/{exam_id}/result
- Auth: Required

请求：
```json
{
  "actual_score": 93,
  "notes": "Need more vocabulary review"
}
```

### 7.5 考试趋势
- GET /exams/trends?subject=English&period=90d
- Auth: Required

## 8. 时间安排接口 (/schedules)

### 8.1 创建日程项
- POST /schedules/items
- Auth: Required

请求：
```json
{
  "type": "study",
  "title": "Math Practice",
  "start_time": "2026-06-14T10:00:00Z",
  "end_time": "2026-06-14T10:45:00Z",
  "reminder_minutes": 15
}
```

### 8.2 日程列表
- GET /schedules/items?view=week&start=2026-06-10&end=2026-06-17
- Auth: Required

### 8.3 冲突检测
- POST /schedules/conflicts/check
- Auth: Required

请求：
```json
{
  "start_time": "2026-06-14T10:30:00Z",
  "end_time": "2026-06-14T11:00:00Z"
}
```

响应：
```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "has_conflict": true,
    "conflicts": [
      {
        "item_id": "sch_001",
        "title": "Math Practice"
      }
    ]
  }
}
```

### 8.4 更新日程项
- PUT /schedules/items/{item_id}
- Auth: Required

### 8.5 删除日程项
- DELETE /schedules/items/{item_id}
- Auth: Required

## 9. 家庭协调接口 (/family)

### 9.1 创建家庭关联（监护人绑定学生）
- POST /family/links
- Auth: Required (guardian/admin)

请求：
```json
{
  "student_user_id": "usr_student_1",
  "permission_level": "full"
}
```

### 9.2 家庭关联列表
- GET /family/links
- Auth: Required

### 9.3 分配家庭任务
- POST /family/tasks
- Auth: Required

请求：
```json
{
  "title": "Check homework completion",
  "assignee_user_id": "usr_guardian_1",
  "due_date": "2026-06-15T13:00:00Z"
}
```

### 9.4 任务评论
- POST /family/tasks/{task_id}/comments
- Auth: Required

请求：
```json
{
  "content": "Great progress today!"
}
```

### 9.5 周报摘要
- GET /family/weekly-summary?week_start=2026-06-08
- Auth: Required (guardian/admin)

## 10. 通知接口 (/notifications)

### 10.1 获取通知列表
- GET /notifications?page=1&page_size=20
- Auth: Required

### 10.2 标记已读
- PATCH /notifications/{notification_id}/read
- Auth: Required

## 11. 管理接口 (/admin)（可选，Phase 1 精简）

### 11.1 查询用户列表
- GET /admin/users?page=1&page_size=20&role=student
- Auth: Required (admin)

### 11.2 冻结/解冻用户
- PATCH /admin/users/{user_id}/status
- Auth: Required (admin)

请求：
```json
{
  "status": "active"
}
```

## 12. 错误码清单
- OK: 成功
- UNAUTHORIZED: 未登录或 token 无效
- FORBIDDEN: 无权限访问
- VALIDATION_ERROR: 参数校验失败
- RESOURCE_NOT_FOUND: 资源不存在
- CONFLICT: 资源冲突（如用户名重复、日程冲突）
- RATE_LIMITED: 请求过频
- EMAIL_NOT_VERIFIED: 邮箱未验证
- TOKEN_EXPIRED: token 过期
- INTERNAL_ERROR: 服务内部错误

## 13. 权限矩阵（简版）
- Student:
  - 可访问自己的 profile/homework/exams/schedules/ai。
  - 可查看家庭协同中授权给自己的内容。
- Guardian:
  - 可访问自身信息。
  - 可访问已绑定学生在授权范围内的数据。
  - 可发起家庭任务、查看周报。
- Admin:
  - 可执行用户管理与审计查询。

## 14. OpenAPI 与联调约定
- 需输出 /openapi.json 与 Swagger UI。
- 所有新增接口必须同步更新 OpenAPI schema。
- 前后端联调环境至少包含：
  - Entra 测试租户
  - 可用的 JWT 签发与刷新链路
  - 核心 5 个业务模块可用接口

## 15. 版本演进建议
- v1: 单体 API（模块化代码组织）。
- v1.1: 增加 Webhook/事件总线支持异步通知。
- v2: 按领域拆分独立服务（如 ai-service 独立扩展）。
