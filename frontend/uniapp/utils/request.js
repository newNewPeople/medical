// utils/request.js
// 请求封装：统一 token 携带、加载提示、错误处理

import { getToken, isTokenExpired, clearAuth } from "@/utils/auth";

const BASE_URL = "https://api.your-domain.com";
let loadingCount = 0;

function showLoading() {
  loadingCount += 1;
  if (loadingCount === 1) {
    uni.showLoading({ title: "加载中...", mask: true });
  }
}

function hideLoading() {
  loadingCount = Math.max(0, loadingCount - 1);
  if (loadingCount === 0) {
    uni.hideLoading();
  }
}

function redirectLogin() {
  clearAuth();
  uni.showToast({
    title: "登录已过期，请重新登录",
    icon: "none",
    duration: 1800,
  });
  setTimeout(() => {
    uni.reLaunch({ url: "/pages/login/login" });
  }, 500);
}

export default function request(options = {}) {
  const {
    url,
    method = "GET",
    data = {},
    headers = {},
    showGlobalLoading = true,
  } = options;

  if (!url) {
    return Promise.reject(new Error("请求地址不能为空"));
  }

  if (showGlobalLoading) showLoading();

  const token = getToken();
  if (token && isTokenExpired()) {
    hideLoading();
    redirectLogin();
    return Promise.reject(new Error("token expired"));
  }

  return new Promise((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${url}`,
      method,
      data,
      header: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...headers,
      },
      timeout: 10000,
      success: (res) => {
        const payload = res.data || {};

        // 401 统一跳转登录
        if (res.statusCode === 401 || payload.code === 2001) {
          redirectLogin();
          reject(new Error(payload.msg || "登录失效"));
          return;
        }

        // 业务层错误统一 toast
        if (res.statusCode >= 400 || payload.code !== 0) {
          const message = payload.msg || "网络出错，请重试";
          uni.showToast({ title: message, icon: "none" });
          reject(new Error(message));
          return;
        }

        resolve(payload);
      },
      fail: () => {
        const networkMessage = "网络出错，请重试";
        uni.showToast({ title: networkMessage, icon: "none" });
        reject(new Error(networkMessage));
      },
      complete: () => {
        if (showGlobalLoading) hideLoading();
      },
    });
  });
}
