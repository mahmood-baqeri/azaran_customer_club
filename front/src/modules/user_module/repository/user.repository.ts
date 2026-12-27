// src/modules/user_module/repository/user.repository.ts

import { userApi, type UpdateProfileInput } from "../api/user.api";
import type { UserMe } from "../interface/user.types";
import { Token, UserId } from "../../../shared/constants/storage-keys";

let fullProfileRequest: { key: string; promise: Promise<UserMe> } | null = null;

export const userRepository = {
  // ✅ دریافت دیتای جامع (آمار، فعالیت‌ها، پروفایل)
  async loadFullInformation(): Promise<UserMe> {
    const key = `${localStorage.getItem(UserId) ?? ""}:${localStorage.getItem(Token) ?? ""}`;
    if (fullProfileRequest?.key === key) return fullProfileRequest.promise;
    const promise = userApi.full_information().then(res => res.data);
    fullProfileRequest = { key, promise };
    try {
      return await promise;
    } finally {
      if (fullProfileRequest?.promise === promise) fullProfileRequest = null;
    }
  },

  // ✅ (اختیاری) اگر فقط دیتای پایه پروفایل را خواستید
  async loadProfile(): Promise<UserMe> {
    const res = await userApi.profile();
    return res.data;
  },

  async updateProfile(input: UpdateProfileInput): Promise<UserMe> {
    const res = await userApi.updateProfile(input);
    return res.data;
  },

  async setRole(nature: NonNullable<UpdateProfileInput["nature"]>): Promise<UserMe> {
    return (await userApi.setRole(nature)).data;
  },

  async changePassword(fields: FormData): Promise<void> {
    await userApi.changePassword(fields);
  },

  async uploadAvatar(file: File): Promise<UserMe> {
    const res = await userApi.uploadAvatar(file);
    return res.data;
  },

  async setInitialPassword(password: string): Promise<void> {
    await userApi.setInitialPassword(password);
  },
};