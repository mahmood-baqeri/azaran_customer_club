import { reviewApi } from "../api/review.api";
import type { SurveyAnswer } from "../interface/review.types";

export const reviewRepository = {
  async getSurvey() {
    const response = await reviewApi.getSurvey();
    if (response.status !== "Success") throw new Error(response.message);
    return response.data;
  },
  async submit(topic: number, answers: SurveyAnswer[], feedback: Record<string, string>) {
    const response = await reviewApi.submit(topic, answers, feedback);
    if (response.status !== "Success") throw new Error(response.message);
    return response.data;
  },
};
