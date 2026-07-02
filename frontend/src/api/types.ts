export interface ApiResponse<T> {
  code: string;
  message: string;
  data: T;
}

export interface Pagination {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface Paginated<T> {
  items: T[];
  pagination: Pagination;
}

export interface AuthUser {
  user_id: string;
  username: string;
  email: string;
  role: string;
  email_verified: boolean;
}

export interface TokenBundle {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: {
    user_id: string;
    role: string;
    email_verified: boolean;
  };
}

export interface Profile {
  user_id: string;
  age: number | null;
  gender: string | null;
  occupation: string | null;
  grade: string | null;
  school: string | null;
}

export interface HomeworkTask {
  task_id: string;
  user_id: string;
  title: string;
  subject: string;
  due_date: string;
  priority: string;
  status: string;
}

export interface Exam {
  exam_id: string;
  user_id: string;
  subject: string;
  exam_date: string;
  scope: string;
  target_score: number;
  actual_score: number | null;
  notes?: string | null;
}

export interface ExamTrend {
  subject: string | null;
  period: string;
  count: number;
  average_score: number | null;
  scores: number[];
}

export interface ScheduleItem {
  item_id: string;
  user_id: string;
  type: string;
  title: string;
  start_time: string;
  end_time: string;
  reminder_minutes: number | null;
}

export interface ConflictResult {
  has_conflict: boolean;
  conflicts: { item_id: string; title: string }[];
}

export interface AIConversation {
  conversation_id: string;
  title: string;
  created_at: string;
}

export interface AIMessage {
  message_id: string;
  user_message?: string;
  assistant_reply: string;
  safety_filtered: boolean;
  created_at: string;
}

export interface FamilyTask {
  task_id: string;
  title: string;
  assignee_user_id: string;
  creator_user_id: string;
  due_date: string;
}

export interface FamilyComment {
  comment_id: string;
  user_id: string;
  content: string;
  created_at: string;
}

export interface RewardMember {
  member_id: string;
  name: string;
  emoji: string;
  badge: string;
  flowers: number;
}

export interface PickResult {
  member_id: string;
  name: string;
  emoji: string;
  badge: string;
}

export interface BusinessShop {
  id: string;
  name: string;
  icon: string;
  desc: string;
  level: number;
  income: number;
  next_cost: number;
}

export interface BusinessState {
  money: number;
  total_earned: number;
  income_per_second: number;
  shops: BusinessShop[];
  offline_earned?: number;
}

export interface OutingIdea {
  idea_id: string;
  name: string;
  icon: string;
}

export interface OutingSuggestion {
  idea: OutingIdea;
  proposer: { name: string; emoji: string; badge: string } | null;
}
