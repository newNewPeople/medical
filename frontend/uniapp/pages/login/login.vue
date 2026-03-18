<template>
  <view class="container">
    <view class="title">登录</view>
    <button class="login-btn" @click="mockLogin">微信授权登录（示例）</button>
  </view>
</template>

<script setup>
import { setAuth } from "@/utils/auth";

function mockLogin() {
  // 示例登录：实际项目中由后端签发 token
  setAuth({
    token: "mock_token_replace_with_real_token",
    refreshToken: "mock_refresh_token",
  });
  uni.setStorageSync("user_id", 1);
  uni.switchTab({ url: "/pages/index/index" });
}
</script>

<style scoped>
.container {
  padding: 24rpx;
}
.title {
  font-size: 36rpx;
  font-weight: 600;
  color: #2f3a4a;
  margin-bottom: 24rpx;
}
.login-btn {
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 12rpx;
  background: #2f8ff7;
  color: #fff;
  font-size: 30rpx;
}
</style>
