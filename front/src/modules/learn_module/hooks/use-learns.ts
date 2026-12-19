import { useEffect, useState } from "react";
import { learnRepository } from "../repository/learn.repository";
import type { LearnCategory, LearnItem } from "../interface/learn.types";
import { getErrorMessage } from "../../../shared/api/errors";

export function useLearns() {
  const [categories, setCategories] = useState<LearnCategory[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [videos, setVideos] = useState<LearnItem[]>([]);
  const [loadingCategories, setLoadingCategories] = useState(true);
  const [loadingVideos, setLoadingVideos] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    learnRepository.categories().then(items => {
      if (!active) return;
      setCategories(items);
      setLoadingVideos(items.length > 0);
      setSelectedId(items[0]?.id ?? null);
    }).catch(err => {
      if (active) setError(getErrorMessage(err, "دریافت دسته‌ها ناموفق بود."));
    }).finally(() => {
      if (active) setLoadingCategories(false);
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (selectedId === null) return;
    let active = true;
    learnRepository.list(selectedId).then(items => {
      if (active) setVideos(items);
    }).catch(err => {
      if (active) setError(getErrorMessage(err, "دریافت ویدیوها ناموفق بود."));
    }).finally(() => {
      if (active) setLoadingVideos(false);
    });
    return () => { active = false; };
  }, [selectedId]);

  function select(id: number) {
    if (id === selectedId) return;
    setError("");
    setVideos([]);
    setLoadingVideos(true);
    setSelectedId(id);
  }

  return { categories, selectedId, videos, select, loading: loadingCategories || loadingVideos, error };
}
