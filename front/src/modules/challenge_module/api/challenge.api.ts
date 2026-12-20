import { apiGET, apiPOST } from "../../../shared/api/http";
import { BASE_URL } from "../../../shared/constants/env";
import type { Operation, PlayValue, Week } from "../interface/challenge.types";

type Envelope = { data: Week };
const endpoint = `${BASE_URL}challenges/`;

export const challengeApi = {
  status: () => apiGET<Envelope>(endpoint),
  action: (day: string, operation: Operation, value?: PlayValue, challengeId?: number | null) =>
    apiPOST<Envelope>(`${endpoint}action/`, { day, operation, value, challenge_id: challengeId }),
};
