import { apiGET } from "../../../shared/api/http";
import { BASE_URL } from "../../../shared/constants/env";
import type { ApiResponse, LearnCategory, LearnItem } from "../interface/learn.types";

export const learnApi = {
  categories: () => apiGET<ApiResponse<LearnCategory[]>>(`${BASE_URL}learn/categories/`),
  list: (categoryId: number) => apiGET<ApiResponse<LearnItem[]>>(
    `${BASE_URL}learn/list/`, { category_id: categoryId },
  ),
  detail: (id: number) => apiGET<ApiResponse<LearnItem>>(`${BASE_URL}learn/${id}/`),
};
