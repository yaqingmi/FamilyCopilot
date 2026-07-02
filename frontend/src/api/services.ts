import { apiRequest } from './client';
import type {
  AIConversation,
  AIMessage,
  AuthUser,
  BusinessState,
  ConflictResult,
  Exam,
  ExamTrend,
  FamilyComment,
  FamilyTask,
  HomeworkTask,
  OutingIdea,
  OutingSuggestion,
  Paginated,
  PickResult,
  Profile,
  RewardMember,
  ScheduleItem,
} from './types';

// --- Auth / user ---
export const getMe = () => apiRequest<AuthUser>('/auth/me');

// --- Profile ---
export const getProfile = () => apiRequest<Profile>('/profiles/me');
export const updateProfile = (body: Partial<Profile>) =>
  apiRequest<{ updated: boolean }>('/profiles/me', { method: 'PUT', body });

// --- Homework ---
export const listHomework = (params: { subject?: string; status?: string; sort?: string } = {}) => {
  const qs = new URLSearchParams();
  if (params.subject) qs.set('subject', params.subject);
  if (params.status) qs.set('status', params.status);
  if (params.sort) qs.set('sort', params.sort);
  const suffix = qs.toString() ? `?${qs}` : '';
  return apiRequest<Paginated<HomeworkTask>>(`/homework/tasks${suffix}`);
};
export const createHomework = (body: {
  title: string;
  subject: string;
  due_date: string;
  priority: string;
  status: string;
}) => apiRequest<{ task_id: string }>('/homework/tasks', { method: 'POST', body });
export const updateHomeworkStatus = (taskId: string, status: string) =>
  apiRequest<HomeworkTask>(`/homework/tasks/${taskId}/status`, { method: 'PATCH', body: { status } });
export const deleteHomework = (taskId: string) =>
  apiRequest<{ deleted: boolean }>(`/homework/tasks/${taskId}`, { method: 'DELETE' });

// --- Exams ---
export const listExams = (subject?: string) => {
  const suffix = subject ? `?subject=${encodeURIComponent(subject)}` : '';
  return apiRequest<Paginated<Exam>>(`/exams${suffix}`);
};
export const createExam = (body: {
  subject: string;
  exam_date: string;
  scope: string;
  target_score: number;
}) => apiRequest<{ exam_id: string }>('/exams', { method: 'POST', body });
export const recordExamResult = (examId: string, actualScore: number, notes: string) =>
  apiRequest<Exam>(`/exams/${examId}/result`, { method: 'POST', body: { actual_score: actualScore, notes } });
export const getExamTrends = (subject?: string) => {
  const suffix = subject ? `?subject=${encodeURIComponent(subject)}` : '';
  return apiRequest<ExamTrend>(`/exams/trends${suffix}`);
};

// --- Schedules ---
export const listSchedules = (start?: string, end?: string) => {
  const qs = new URLSearchParams();
  if (start) qs.set('start', start);
  if (end) qs.set('end', end);
  const suffix = qs.toString() ? `?${qs}` : '';
  return apiRequest<{ view: string; items: ScheduleItem[] }>(`/schedules/items${suffix}`);
};
export const createSchedule = (body: {
  type: string;
  title: string;
  start_time: string;
  end_time: string;
  reminder_minutes: number | null;
}) => apiRequest<ScheduleItem>('/schedules/items', { method: 'POST', body });
export const deleteSchedule = (itemId: string) =>
  apiRequest<{ deleted: boolean }>(`/schedules/items/${itemId}`, { method: 'DELETE' });
export const checkConflict = (startTime: string, endTime: string) =>
  apiRequest<ConflictResult>('/schedules/conflicts/check', {
    method: 'POST',
    body: { start_time: startTime, end_time: endTime },
  });

// --- AI assistant ---
export const createConversation = (title: string) =>
  apiRequest<AIConversation>('/ai/conversations', { method: 'POST', body: { title } });
export const sendMessage = (conversationId: string, message: string, context?: Record<string, unknown>) =>
  apiRequest<AIMessage>(`/ai/conversations/${conversationId}/messages`, {
    method: 'POST',
    body: { message, context },
  });
export const listMessages = (conversationId: string) =>
  apiRequest<Paginated<AIMessage>>(`/ai/conversations/${conversationId}/messages`);

// --- Family ---
export const createFamilyTask = (body: { title: string; assignee_user_id: string; due_date: string }) =>
  apiRequest<FamilyTask>('/family/tasks', { method: 'POST', body });
export const addFamilyComment = (taskId: string, content: string) =>
  apiRequest<FamilyComment>(`/family/tasks/${taskId}/comments`, { method: 'POST', body: { content } });
export const listFamilyLinks = () =>
  apiRequest<{ items: { link_id: string; guardian_user_id: string; student_user_id: string; permission_level: string }[] }>(
    '/family/links',
  );

// --- 小红花奖励榜 ---
export const listRewardMembers = () => apiRequest<{ items: RewardMember[] }>('/rewards/members');
export const createRewardMember = (body: { name: string; emoji?: string; badge?: string }) =>
  apiRequest<RewardMember>('/rewards/members', { method: 'POST', body });
export const changeFlowers = (memberId: string, delta: number) =>
  apiRequest<RewardMember>(`/rewards/members/${memberId}/flowers`, { method: 'PATCH', body: { delta } });
export const deleteRewardMember = (memberId: string) =>
  apiRequest<{ deleted: boolean }>(`/rewards/members/${memberId}`, { method: 'DELETE' });

// --- 随机抽选 ---
export const pickMember = () => apiRequest<PickResult>('/picker/pick');

// --- 小小企业家 ---
export const getBusinessGame = () => apiRequest<BusinessState>('/business/game');
export const buyShop = (shopId: string) =>
  apiRequest<BusinessState>('/business/game/buy', { method: 'POST', body: { shop_id: shopId } });
export const resetBusinessGame = () => apiRequest<BusinessState>('/business/game/reset', { method: 'POST' });

// --- 出去玩的好主意 ---
export const listOutings = () => apiRequest<{ items: OutingIdea[] }>('/outings');
export const createOuting = (body: { name: string; icon?: string }) =>
  apiRequest<OutingIdea>('/outings', { method: 'POST', body });
export const deleteOuting = (ideaId: string) =>
  apiRequest<{ deleted: boolean }>(`/outings/${ideaId}`, { method: 'DELETE' });
export const suggestOuting = () => apiRequest<OutingSuggestion>('/outings/suggest');
