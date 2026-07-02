# Product Requirements Document (PRD)

## 1. Product Name
FamilyCopilot

## 2. Product Overview
FamilyCopilot is a web-based family learning management platform for elementary school students and their families. The product provides an AI assistant, homework and exam management, time scheduling, and family coordination features in one integrated experience.

The system uses a Python backend and a decoupled frontend that supports both desktop and mobile access.

## 3. Goals and Objectives
- Help elementary students manage study tasks and build good learning habits.
- Improve family collaboration around learning plans and daily schedules.
- Reduce communication cost between student and guardians through shared task visibility.
- Provide AI-assisted support for learning and planning.

## 4. Scope
### 4.1 In Scope
- User registration and login.
- First-time email verification during account activation.
- Role-aware personal profile management.
- AI assistant.
- Homework management.
- Exam management.
- Time scheduling.
- Family coordination.
- Azure-compatible deployment architecture.

### 4.2 Out of Scope (Phase 1)
- Native iOS/Android apps.
- Real-time video tutoring.
- Third-party school SIS deep integrations.

## 5. Target Users
- Primary users: Elementary school students.
- Secondary users: Parents/guardians.

## 6. User Roles
- Student
- Guardian
- Admin (operations/support)

## 7. Core Functional Requirements

### 7.1 Account and Authentication
1. Users can register with username and password.
2. First-time registration requires email verification before account activation.
3. Users can log in with username and password after verification.
4. Users can log out securely.
5. Password reset via verified email is supported.

### 7.2 Profile Management
Users can view and edit personal profile information.

Required profile fields:
- Age
- Gender
- Occupation

Additional required fields for Student role:
- Grade
- School

### 7.3 AI Assistant
1. Provide conversational learning support.
2. Answer study-related questions with age-appropriate responses.
3. Help students break down homework and exam preparation tasks.
4. Offer schedule suggestions based on pending tasks.
5. Keep conversation history per user account.

### 7.4 Homework Management
1. Create homework tasks (title, subject, due date, priority, status).
2. Edit and delete homework tasks.
3. Mark tasks as completed/in progress/not started.
4. Filter and sort by date, subject, and status.
5. Provide reminders before due dates.

### 7.5 Exam Management
1. Create exam records (subject, exam date, scope, target score).
2. Build revision plans linked to each exam.
3. Track preparation progress.
4. Record exam results and post-exam notes.
5. Generate simple performance trend views.

### 7.6 Time Scheduling
1. Calendar view (day/week/month).
2. Add study blocks, family events, and breaks.
3. Conflict detection for overlapping schedules.
4. Reminder notifications for upcoming items.
5. Recommended study plan generation via AI assistant.

### 7.7 Family Coordination
1. Shared household learning board for student and guardians.
2. Task assignment between family members.
3. Comment/notes on tasks and schedule items.
4. Consent-based visibility controls for student data.
5. Weekly summary for guardians.

## 8. Non-Functional Requirements

### 8.1 Architecture
- Frontend and backend must be separated (front-end/back-end decoupled).
- Services should follow high cohesion and low coupling principles.
- API-first design with clear versioning strategy.

### 8.2 Performance
- P95 API response time under 500 ms for core read operations.
- Support at least 5,000 monthly active users in Phase 1.

### 8.3 Security and Compliance
- Passwords must be hashed using a modern algorithm (e.g., Argon2 or bcrypt).
- JWT or secure session authentication.
- Email verification token expiration and replay protection.
- HTTPS enforced in all environments.
- Basic audit logging for auth and profile updates.
- Data privacy controls appropriate for minors.

### 8.4 Availability and Reliability
- Target uptime: 99.9% (production).
- Daily backup for critical data.
- Graceful degradation for non-critical AI features.

### 8.5 Usability and Accessibility
- Responsive web UI for desktop and mobile browsers.
- Language support baseline: English (Phase 1).
- Accessible forms and readable typography for children and guardians.

## 9. Technical Requirements

### 9.1 Backend
- Language/framework: Python (recommended: FastAPI or Django REST Framework).
- Modular domain services: auth, profile, homework, exams, scheduling, family-coordination, AI-assistant.
- Relational database (recommended: PostgreSQL).
- Background job processing for email and reminders.

### 9.2 Frontend
- Technology is flexible (React/Vue/Angular or equivalent).
- Must consume backend APIs through a clear service layer.
- Must support responsive layout for phone and desktop.

### 9.3 Deployment (Azure-Compatible)
Recommended Azure resources:
- Azure App Service or Azure Container Apps (web/API hosting)
- Azure Database for PostgreSQL
- Azure Storage (attachments/static assets)
- Azure Key Vault (secrets)
- Azure Monitor + Application Insights (observability)
- Azure Communication Services or SendGrid integration (email verification)

## 10. Data Model (High Level)
- User: id, username, password_hash, email, email_verified, role, created_at
- Profile: user_id, age, gender, occupation, grade (nullable), school (nullable)
- HomeworkTask: id, user_id, subject, title, due_date, status, priority
- Exam: id, user_id, subject, exam_date, scope, target_score, actual_score
- ScheduleItem: id, user_id, type, title, start_time, end_time, reminder
- FamilyLink: id, student_user_id, guardian_user_id, permission_level
- AIConversation: id, user_id, messages, created_at

## 11. API Design Principles
- RESTful APIs with resource-based endpoints.
- Clear ownership boundaries by domain module.
- Standardized error response format.
- Idempotency for critical write operations when needed.
- OpenAPI documentation required.

## 12. Success Metrics (KPIs)
- Registration-to-verification completion rate >= 80%.
- Weekly active users / monthly active users >= 45%.
- Homework on-time completion rate improvement >= 20% within 3 months.
- Guardian weekly engagement rate >= 50%.
- AI assistant satisfaction score >= 4.2/5.

## 13. Milestones (Suggested)
1. M1: Core auth + profile + email verification.
2. M2: Homework and exam modules.
3. M3: Scheduling and family coordination.
4. M4: AI assistant integration and optimization.
5. M5: Azure production deployment and monitoring.

## 14. Risks and Mitigation
- Risk: Low email verification completion.
  - Mitigation: clear UX prompts, resend email, spam-folder guidance.
- Risk: AI response quality for children.
  - Mitigation: safety filtering, prompt controls, guardian feedback loop.
- Risk: Privacy concerns for minors.
  - Mitigation: strict access controls, data minimization, audit logs.

## 15. Acceptance Criteria (Phase 1)
- User can register with username/password and complete email verification.
- Verified user can log in and log out.
- User can view/edit profile with required fields.
- Student profile includes grade and school.
- All five core features are available: AI assistant, homework, exam, scheduling, family coordination.
- Responsive UI works on both desktop and mobile browsers.
- System can be deployed on Azure with documented infrastructure components.
- Frontend and backend are independently deployable and loosely coupled.
