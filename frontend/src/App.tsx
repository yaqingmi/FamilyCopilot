import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from '@/auth/AuthContext';
import { ProtectedRoute } from '@/auth/ProtectedRoute';
import { AppLayout } from '@/components/AppLayout';
import { LoginPage } from '@/pages/LoginPage';
import { DashboardPage } from '@/pages/DashboardPage';
import { AssistantPage } from '@/pages/AssistantPage';
import { HomeworkPage } from '@/pages/HomeworkPage';
import { ExamsPage } from '@/pages/ExamsPage';
import { SchedulePage } from '@/pages/SchedulePage';
import { FamilyPage } from '@/pages/FamilyPage';
import { RewardsPage } from '@/pages/RewardsPage';
import { BusinessPage } from '@/pages/BusinessPage';
import { OutingsPage } from '@/pages/OutingsPage';
import { ProfilePage } from '@/pages/ProfilePage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <ProtectedRoute>
                <AppLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="assistant" element={<AssistantPage />} />
            <Route path="homework" element={<HomeworkPage />} />
            <Route path="exams" element={<ExamsPage />} />
            <Route path="schedule" element={<SchedulePage />} />
            <Route path="family" element={<FamilyPage />} />
            <Route path="rewards" element={<RewardsPage />} />
            <Route path="business" element={<BusinessPage />} />
            <Route path="outings" element={<OutingsPage />} />
            <Route path="profile" element={<ProfilePage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
