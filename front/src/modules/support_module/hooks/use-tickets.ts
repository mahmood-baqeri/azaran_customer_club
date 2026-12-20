// src/modules/support_module/hooks/use-tickets.ts

import { useCallback, useEffect, useState } from "react";
import { supportRepository } from "../repository/support.repository";
import type { SupportTicket } from "../interface/support.types";

export const useTickets = () => {
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setTickets(await supportRepository.listTickets());
    } catch {
      setError("دریافت سوابق پیام‌ها ناموفق بود.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  return { tickets, loading, error, refresh };
};