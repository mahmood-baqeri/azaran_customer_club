export type Rating = "very_little" | "little" | "average" | "a_lot" | "very_much" | "unknown";
export interface SurveyTopic { id: number; title: string; image: string | null; done: boolean }
export interface SurveyQuestion {
  id: number; question: string; kind: "rating" | "choice" | "text";
  options: { value: string; label: string }[];
  depends_on: number | null; condition_value: string;
}
export interface SurveyState {
  topics: SurveyTopic[]; current: number | null; available: boolean;
  next_available_at: string | null; points_per_question: number; questions: SurveyQuestion[];
  feedback_fields: string[];
  last_completed_title: string | null;
}
export interface SurveyAnswer { question_id: number; answer: string; explanation?: string }
export interface SurveyResult { points: number; balance: number; next_available_at: string }
export interface ApiResponse<T> { status: "Success" | "Error"; message: string; data: T }
