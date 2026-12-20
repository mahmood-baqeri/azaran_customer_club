import { useEffect, useRef, useState } from "react";
import type { Operation, PlayValue, Week } from "../interface/challenge.types";
import { challengeRepository } from "../repository/challenge.repository";

export function useWeeklyChallenge() {
  const [week, setWeek] = useState<Week | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const [order, setOrder] = useState<number[]>([]);
  const [remaining, setRemaining] = useState(0);
  const busyRef = useRef(false);
  const mounted = useRef(false);

  function accept(data: Week) {
    setWeek(data);
    setOrder(data.today?.game_data?.order ?? []);
    setSelected(null);
  }

  useEffect(() => {
    let active = true;
    mounted.current = true;
    challengeRepository.status().then((data) => { if (active) accept(data); })
      .catch(() => { if (active) setError("دریافت چالش‌ها ناموفق بود. صفحه را دوباره بارگذاری کنید."); });
    return () => { active = false; mounted.current = false; };
  }, []);

  useEffect(() => {
    if (!week?.today?.deadline || week.today.result) return;
    const duration = Date.parse(week.today.deadline) - Date.parse(week.server_time);
    const started = performance.now();
    const update = () => setRemaining(Math.max(0, Math.ceil((duration - performance.now() + started) / 1000)));
    update();
    const timer = window.setInterval(update, 250);
    return () => window.clearInterval(timer);
  }, [week]);


  async function act(operation: Operation, value?: PlayValue, revealWheel?: (segment: number) => Promise<void>) {
    if (!week || busyRef.current) return;
    busyRef.current = true;
    setBusy(true);
    setError("");
    try {
      const data = await challengeRepository.action(week.date, operation, value, week.today?.challenge_id);
      if (!mounted.current) return;
      const segment = data.today?.result?.segment;
      if (segment !== undefined) await revealWheel?.(segment);
      if (mounted.current) accept(data);
    } catch (failure) {
      if (mounted.current) setError(failure instanceof Error ? failure.message : "انجام چالش ناموفق بود.");
    } finally {
      busyRef.current = false;
      if (mounted.current) setBusy(false);
    }
  }

  function swap(index: number) {
    if (selected === null) {
      setSelected(index);
      return;
    }
    const updated = [...order];
    [updated[selected], updated[index]] = [updated[index], updated[selected]];
    setOrder(updated);
    setSelected(null);
  }

  return { week, error, busy, selected, setSelected, order, remaining, act, swap };
}
