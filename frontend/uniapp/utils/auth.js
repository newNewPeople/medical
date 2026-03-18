// utils/auth.js
// 统一登录态管理：token 存储、刷新、过期校验

const TOKEN_KEY = "nutrition_token";
const REFRESH_TOKEN_KEY = "nutrition_refresh_token";
const TOKEN_EXPIRE_AT_KEY = "nutrition_token_expire_at";
const TOKEN_DAYS = 7;

export function setAuth({ token, refreshToken }) {
  const expireAt = Date.now() + TOKEN_DAYS * 24 * 60 * 60 * 1000;
  uni.setStorageSync(TOKEN_KEY, token);
  uni.setStorageSync(REFRESH_TOKEN_KEY, refreshToken || "");
  uni.setStorageSync(TOKEN_EXPIRE_AT_KEY, expireAt);
}

export function getToken() {
  return uni.getStorageSync(TOKEN_KEY) || "";
}

export function getRefreshToken() {
  return uni.getStorageSync(REFRESH_TOKEN_KEY) || "";
}

export function getTokenExpireAt() {
  return Number(uni.getStorageSync(TOKEN_EXPIRE_AT_KEY) || 0);
}

export function isTokenExpired() {
  const expireAt = getTokenExpireAt();
  if (!expireAt) return true;
  return Date.now() >= expireAt;
}

export function clearAuth() {
  uni.removeStorageSync(TOKEN_KEY);
  uni.removeStorageSync(REFRESH_TOKEN_KEY);
  uni.removeStorageSync(TOKEN_EXPIRE_AT_KEY);
}

/**
 * 尝试刷新 token（示例实现）
 * 实际项目可对接 /api/v1/auth/refresh/
 */
export async function tryRefreshToken() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return false;

  try {
    const [error, response] = await uni.request({
      url: "https://api.your-domain.com/api/v1/auth/refresh/",
      method: "POST",
      data: { refresh_token: refreshToken },
      timeout: 10000,
    });

    if (error || response.statusCode !== 200) return false;

    const result = response.data || {};
    if (result.code !== 0 || !result.data?.token) return false;

    setAuth({
      token: result.data.token,
      refreshToken: result.data.refresh_token || refreshToken,
    });
    return true;
  } catch (e) {
    return false;
  }
}

/**
 * 页面级守卫：需要登录时调用
 */
export function ensureLogin() {
  const token = getToken();
  if (!token || isTokenExpired()) {
    clearAuth();
    uni.reLaunch({ url: "/pages/login/login" });
    return false;
  }
  return true;
}
