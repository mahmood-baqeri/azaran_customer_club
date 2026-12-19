import { learnApi } from "../api/learn.api";

export const learnRepository = {
  async categories() { return (await learnApi.categories()).data; },
  async list(categoryId: number) { return (await learnApi.list(categoryId)).data; },
  async detail(id: number) { return (await learnApi.detail(id)).data; },
};
