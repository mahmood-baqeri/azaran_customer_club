import { apiGET, apiPOST } from "../../../shared/api/http";
import { BASE_URL } from "../../../shared/constants/env";
import type { ApiResponse, SurveyAnswer, SurveyResult, SurveyState } from "../interface/review.types";

export const reviewApi = {
  getSurvey: (): Promise<ApiResponse<SurveyState>> => apiGET(`${BASE_URL}review/topics/`, {}, true),
  submit: (topic_id: number, answers: SurveyAnswer[], feedback: Record<string, string>): Promise<ApiResponse<SurveyResult>> =>
    apiPOST(`${BASE_URL}review/submit/`, { topic_id, answers, feedback }, true),
};
