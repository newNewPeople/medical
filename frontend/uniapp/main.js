// main.js
// Uniapp(Vue3) 全局入口文件
// 目标：挂载请求工具、鉴权工具、全局配置

import { createSSRApp } from "vue";
import App from "./App.vue";
import request from "@/utils/request";
import {
  getToken,
  isTokenExpired,
  clearAuth,
  tryRefreshToken,
} from "@/utils/auth";

/**
 * 应用启动时执行一次轻量鉴权检查：
 * 1. token 不存在：允许进入公开页（由页面守卫决定是否跳转登录）
 * 2. token 存在但过期：尝试刷新，失败后清除本地登录态
 */
async function bootstrapAuth() {
  const token = getToken();
  if (!token) return;

  if (isTokenExpired()) {
    const refreshed = await tryRefreshToken();
    if (!refreshed) {
      clearAuth();
      uni.reLaunch({ url: "/pages/login/login" });
    }
  }
}

export function createApp() {
  const app = createSSRApp(App);

  // 将请求方法挂载到全局，组件中可通过 this.$request 使用
  app.config.globalProperties.$request = request;

  // 全局配置项，业务上可用于灰度开关、版本显示等
  app.config.globalProperties.$appConfig = {
    appName: "术后营养管理",
    tokenExpireDays: 7,
    apiBaseUrl: "https://api.your-domain.com",
  };

  // 触发启动鉴权检查
  bootstrapAuth();

  return {
    app,
  };
}
