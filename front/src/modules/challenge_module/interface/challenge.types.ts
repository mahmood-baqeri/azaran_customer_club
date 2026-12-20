export type Game = "wheel" | "quiz" | "box" | "treasure" | "puzzle" | "attendance";
export type Result = { points: number; correct?: number; won?: boolean; segment?: number;
  weekly_bonus: number; weekly_total?: number; weekly_completed: boolean; balance: number };
export type GameData = { points?: number[]; boxes?: number; question?: string; options?: string[];
  tiles?: { label: string; image: string }[]; tries?: number; picks?: number[];
  image?: string; order?: number[] };
export type Week = {
  date: string; server_time: string; streak: number;
  calendar: { label: string; date: string; title: string | null; game: Game | null;
    completed: boolean; today: boolean }[];
  today: { title: string; description: string; game: Game; attendance?: number; challenge_id: number | null;
    game_data: GameData | null; deadline: string | null; result: Result | null } | null;
};
export type Operation = "start" | "play";
export type PlayValue = number | number[];
