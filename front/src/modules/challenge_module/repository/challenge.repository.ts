import { challengeApi } from "../api/challenge.api";
import type { Operation, PlayValue } from "../interface/challenge.types";

export const challengeRepository = {
  async status() { return (await challengeApi.status()).data; },
  async action(day: string, operation: Operation, value?: PlayValue, challengeId?: number | null) {
    return (await challengeApi.action(day, operation, value, challengeId)).data;
  },
};
