import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { notificationsRepository } from "../repository/notifications.repository";
import { useUser } from "../../user_module/hooks/use-user";
import type { NotificationItemData } from "../interface/notification.types";

// Shared by the sidebar and notification screen.
let unreadCount = 0;
let currentUser: string | null = null;
let requestVersion = 0;
const listeners = new Set<() => void>();
const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
};
const publish = (count: number) => {
  unreadCount = count;
  listeners.forEach(listener => listener());
};

export const useNotifications = (poll = false) => {
  const { user } = useUser();
  const userId = user?.uuid ?? null;
  const getSnapshot = useCallback(() => currentUser === userId ? unreadCount : 0, [userId]);
  const count = useSyncExternalStore(subscribe, getSnapshot, () => 0);
  const refresh = useCallback(async () => {
    if (currentUser !== userId) {
      currentUser = userId;
      requestVersion++;
      publish(0);
    }
    if (!userId) return;
    const version = ++requestVersion;
    try {
      const result = await notificationsRepository.unreadCount();
      if (version === requestVersion && currentUser === userId) {
        publish(Number.isFinite(result) ? Math.max(0, result) : 0);
      }
    } catch (error) {
      console.warn("[notifications] refresh failed:", error);
    }
  }, [userId]);

  useEffect(() => {
    void refresh();
    if (!poll || !userId) return;
    const onFocus = () => { void refresh(); };
    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void refresh();
    }, 60000);
    window.addEventListener("focus", onFocus);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("focus", onFocus);
    };
  }, [refresh, poll, userId]);

  return { count, refresh };
};

// ═══════════════════════════════════════════════════════════
// list + pagination
// ═══════════════════════════════════════════════════════════
export const useNotificationList = (pageSize = 20) => {
  const [items, setItems] = useState<NotificationItemData[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const fetchPage = useCallback(
    async (p: number, append = false) => {
      // ✅ if/else به‌جای ternary به‌عنوان statement
      if (p === 1) {
        setLoading(true);
      } else {
        setLoadingMore(true);
      }
      setError(null);

      try {
        const res = await notificationsRepository.list({
          page: p,
          page_size: pageSize,
        });
        setItems((prev) => (append ? [...prev, ...res.items] : res.items));
        setTotalPages(res.total_pages);
        setPage(p);
      } catch (e) {
        console.error("[notifications] list failed:", e);
        setError("خطا در دریافت اعلان‌ها");
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [pageSize]
  );

  useEffect(() => {
    fetchPage(1);
  }, [fetchPage]);

  const loadMore = useCallback(() => {
    if (page < totalPages && !loadingMore) fetchPage(page + 1, true);
  }, [page, totalPages, loadingMore, fetchPage]);

  const reload = useCallback(() => fetchPage(1), [fetchPage]);

  const markItemRead = useCallback((id: number) => {
    setItems((prev) =>
      prev.map((it) => (it.id === id ? { ...it, is_read: true } : it))
    );
  }, []);

  const markAllLocalRead = useCallback(() => {
    setItems((prev) =>
      prev.map((it) => (it.is_read ? it : { ...it, is_read: true }))
    );
  }, []);

  const removeItem = useCallback((id: number) => {
    setItems((prev) => prev.filter((it) => it.id !== id));
  }, []);

  return {
    items,
    loading,
    loadingMore,
    error,
    page,
    totalPages,
    loadMore,
    reload,
    markItemRead,
    markAllLocalRead,
    removeItem,
  };
};