export interface LearnCategory {
  id: number;
  title: string;
}

export interface LearnItem {
  id: number;
  title: string;
  video: string;
  category: LearnCategory;
}

export interface ApiResponse<T> {
  status: "Success" | "Error";
  message: string;
  data: T;
}
