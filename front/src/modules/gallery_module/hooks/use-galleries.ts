// src/modules/gallery_module/hooks/use-galleries.ts

import { useCallback, useEffect, useState } from "react";
import { getErrorMessage } from "../../../shared/api/errors";
import { galleryRepository } from "../repository/gallery.repository";
import type { Gallery } from "../interface/gallery.types";

export const useGalleries = (filterType: string = "newest") => {
  const [galleries, setGalleries] = useState<Gallery[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setGalleries(await galleryRepository.list(filterType));
    } catch (err) {
      setError(getErrorMessage(err, "دریافت عکس‌ها انجام نشد."));
    } finally {
      setLoading(false);
    }
  }, [filterType]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { galleries, loading, error, refresh, setGalleries };
};