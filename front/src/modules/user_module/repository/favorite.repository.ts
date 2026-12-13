// src/modules/user_module/repository/favorite.repository.ts

import { favoriteApi, type SubmitFavoriteAnswerInput } from "../api/favorite.api";
import type { FavoriteQuestion } from "../interface/user.types";

export const favoriteRepository = {
  async listQuestions(): Promise<FavoriteQuestion[]> {
    const res = await favoriteApi.listQuestions();
    
    // 🟢 لایه محافظتی: بررسی می‌کنیم که آیا data یک آرایه است یا خیر
    if (res && res.data && Array.isArray(res.data)) {
      return res.data;
    }

    // اگر سرور {} فرستاده بود یا دیتا وجود نداشت، یک آرایه خالی برمی‌گردانیم
    return [];
  },

  async submitAnswer(input: SubmitFavoriteAnswerInput): Promise<{
    id: number;
    question_id: number;
    answer: string;
    answer_display: string;
  }> {
    const res = await favoriteApi.submitAnswer(input);
    return res.data;
  },
};