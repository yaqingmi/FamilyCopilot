# FamilyCopilot Frontend (React + TypeScript + Vite)

Responsive web client for FamilyCopilot. Works on desktop and mobile browsers.

## Stack
- React 18 + TypeScript
- Vite
- React Router
- Plain CSS (responsive, no UI framework dependency)

## Auth chain
React -> Microsoft Entra External ID -> FastAPI -> JWT

In production, the Entra token is obtained via MSAL after the OIDC redirect and sent to
`POST /api/v1/auth/exchange`. For local development the backend runs with
`ENTRA_DEV_BYPASS=true`, and the login screen builds a mock unsigned Entra token so you can
sign in with just a username.

## Setup
1. Install dependencies:
   npm install
2. (Optional) Configure API base URL:
   cp .env.example .env
   - Leave `VITE_API_BASE_URL` empty to use the Vite dev proxy to `http://localhost:8000`.
3. Start the dev server (with backend running on port 8000):
   npm run dev
   - App: http://localhost:5173

## Scripts
- `npm run dev` — start dev server
- `npm run build` — type-check and build for production
- `npm run preview` — preview the production build

## Structure
- `src/api/` — typed API client and service layer (clear front-end/back-end boundary)
- `src/auth/` — auth context and protected routes
- `src/components/` — layout and shared UI
- `src/pages/` — feature pages: Dashboard, AI Assistant, Homework, Exams, Schedule, Family, Profile

## Features
- Login/logout with token refresh
- Profile management (age, gender, occupation; grade and school for students)
- AI assistant chat
- Homework management (create, status, delete, filter)
- Exam management (create, record score, performance trend)
- Schedule with conflict detection
- Family coordination (tasks and comments)
