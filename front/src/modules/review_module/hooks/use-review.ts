import { useCallback, useEffect, useState } from "react";
import { reviewRepository } from "../repository/review.repository";
import type { SurveyState } from "../interface/review.types";

export function useReview() {
  const [survey, setSurvey] = useState<SurveyState | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try { setSurvey(await reviewRepository.getSurvey()); }
    catch (e) { setError(e instanceof Error ? e.message : "دریافت نظرسنجی انجام نشد."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void refresh(); }, [refresh]);
  return { survey, loading, error, refresh };
}
