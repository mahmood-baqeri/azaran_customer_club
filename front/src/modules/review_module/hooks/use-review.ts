import { useCallback, useEffect, useState } from "react";
import { reviewRepository } from "../repository/review.repository";
import { ApiError } from "../../../shared/api/errors";
import type { SurveyState } from "../interface/review.types";

function surveyLoadMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 0) return "ارتباط با سرور برقرار نشد. اتصال اینترنت را بررسی کرده و دوباره تلاش کنید.";
    if (error.status === 403) return "در حال حاضر دسترسی به این نظرسنجی برای شما امکان‌پذیر نیست.";
    if (error.status === 429) return "درخواست‌های زیادی ارسال شده است. کمی صبر کنید و دوباره تلاش کنید.";
  }
  return "در حال حاضر اطلاعات نظرسنجی دریافت نشد. لطفاً کمی بعد دوباره تلاش کنید.";
}

export function useReview() {
  const [survey, setSurvey] = useState<SurveyState | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try { setSurvey(await reviewRepository.getSurvey()); }
    catch (e) { setError(surveyLoadMessage(e)); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);
  return { survey, loading, error, refresh };
}
