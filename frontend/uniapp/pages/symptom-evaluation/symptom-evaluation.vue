<template>
  <view class="page">
    <view class="card">
      <view class="section-title">症状自评（1-5分）</view>
      <view class="section-desc">请根据今日身体感受选择评分，1分最轻，5分最重。</view>

      <!-- 日期选择：支持补录历史日期 -->
      <view class="date-row">
        <text class="label">记录日期</text>
        <picker mode="date" :value="form.record_date" :end="today" @change="onDateChange">
          <view class="date-value">{{ form.record_date }}</view>
        </picker>
      </view>

      <!-- 如果该日期已有记录，提示只读 -->
      <view v-if="isExistingRecord" class="existing-tip">
        该日期已提交评分，已为你回显历史数据，无法重复提交。
      </view>

      <!-- 6类症状列表 -->
      <view v-for="item in symptomItems" :key="item.key" class="symptom-row">
        <view class="symptom-name">{{ item.label }}</view>
        <view class="score-group">
          <view
            v-for="score in scores"
            :key="score"
            class="score-item"
            :class="{ active: form.symptom_list[item.key] === score }"
            @click="selectScore(item.key, score)"
          >
            {{ score }}
          </view>
        </view>
      </view>
    </view>

    <!-- 提交按钮：最小尺寸 >= 80x40 -->
    <button
      class="submit-btn"
      type="primary"
      :disabled="!canSubmit || submitting"
      @click="handleSubmit"
    >
      {{ submitting ? "提交中..." : "提交评分" }}
    </button>
  </view>
</template>

<script setup>
import { computed, reactive, ref } from "vue";
import request from "@/utils/request";
import { ensureLogin } from "@/utils/auth";

// 固定评分选项 1-5
const scores = [1, 2, 3, 4, 5];

// 页面固定的6类症状
const symptomItems = [
  { key: "taste_change", label: "味觉改变" },
  { key: "nausea", label: "恶心" },
  { key: "loss_of_appetite", label: "食欲不振" },
  { key: "diarrhea", label: "腹泻" },
  { key: "oral_mucositis", label: "口腔黏膜反应" },
  { key: "weight_loss", label: "体重下降" },
];

// 生成 yyyy-mm-dd
const today = new Date().toISOString().slice(0, 10);

const form = reactive({
  user_id: Number(uni.getStorageSync("user_id") || 0),
  record_date: today,
  symptom_list: {
    taste_change: null,
    nausea: null,
    loss_of_appetite: null,
    diarrhea: null,
    oral_mucositis: null,
    weight_loss: null,
  },
});

const submitting = ref(false);
const isExistingRecord = ref(false);

/**
 * 校验是否所有评分都已完成
 * 说明：null 代表未选择；已选择必须在 1-5
 */
const allScored = computed(() =>
  symptomItems.every((item) => {
    const score = form.symptom_list[item.key];
    return Number.isInteger(score) && score >= 1 && score <= 5;
  })
);

const canSubmit = computed(() => allScored.value && !isExistingRecord.value);

function selectScore(key, score) {
  if (isExistingRecord.value) return;
  form.symptom_list[key] = score;
}

async function onDateChange(event) {
  form.record_date = event.detail.value;
  await fetchHistoryIfExists();
}

/**
 * 按日期查询是否已有记录：
 * - 有记录：回显评分 + 禁用提交
 * - 无记录：重置评分，允许提交
 */
async function fetchHistoryIfExists() {
  if (!ensureLogin()) return;
  if (!form.user_id) {
    uni.showToast({ title: "用户信息缺失，请重新登录", icon: "none" });
    return;
  }

  try {
    const res = await request({
      url: `/api/v1/symptom/detail/?user_id=${form.user_id}&record_date=${form.record_date}`,
      method: "GET",
    });

    const exists = Boolean(res.data?.exists);
    isExistingRecord.value = exists;

    if (exists) {
      // 回显历史评分（若后端返回为空，保持安全默认值）
      const history = res.data?.symptom_list || {};
      symptomItems.forEach((item) => {
        const value = Number(history[item.key] || 1);
        form.symptom_list[item.key] = value;
      });
      return;
    }

    // 若不存在历史记录，清空评分便于重新填写
    symptomItems.forEach((item) => {
      form.symptom_list[item.key] = null;
    });
  } catch (error) {
    // 查询失败仍允许用户操作，避免阻断流程
    isExistingRecord.value = false;
  }
}

/**
 * 提交自评
 * 交互要求：
 * 1) 未完成评分不允许提交
 * 2) 提交时显示加载状态
 * 3) 成功提示“提交成功”
 * 4) 失败展示后端具体错误
 */
async function handleSubmit() {
  if (!ensureLogin()) return;
  if (!canSubmit.value) return;
  if (!form.user_id) {
    uni.showToast({ title: "用户信息缺失，请重新登录", icon: "none" });
    return;
  }

  submitting.value = true;
  try {
    const payload = {
      user_id: form.user_id,
      symptom_list: form.symptom_list,
      record_date: form.record_date,
    };
    const res = await request({
      url: "/api/v1/symptom/submit/",
      method: "POST",
      data: payload,
      showGlobalLoading: true,
    });

    uni.showToast({ title: "提交成功", icon: "success" });
    isExistingRecord.value = true;

    // 可选：提交成功后可跳到食谱页
    // uni.navigateTo({ url: "/pages/recipe/recipe" });
    console.log("submit_result", res.data);
  } catch (error) {
    uni.showToast({
      title: error?.message || "提交失败，请稍后重试",
      icon: "none",
    });
  } finally {
    submitting.value = false;
  }
}

// 页面首次加载时拉取当天历史记录
fetchHistoryIfExists();
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f2f6fa;
  padding: 20rpx;
  box-sizing: border-box;
}

.card {
  background: #ffffff;
  border-radius: 16rpx;
  padding: 24rpx;
  box-shadow: 0 6rpx 16rpx rgba(29, 52, 84, 0.06);
}

.section-title {
  font-size: 34rpx; /* >=14px */
  color: #2f3a4a;
  font-weight: 600;
}

.section-desc {
  margin-top: 8rpx;
  font-size: 28rpx; /* >=14px */
  color: #6d7a8a;
}

.date-row {
  margin-top: 20rpx;
  padding: 14rpx 18rpx;
  border: 1rpx solid #d9e3ef;
  border-radius: 12rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #f9fbfd;
}

.label {
  font-size: 28rpx;
  color: #425466;
}

.date-value {
  font-size: 28rpx;
  color: #2d8cf0;
  min-height: 30px;
  line-height: 30px;
}

.existing-tip {
  margin-top: 14rpx;
  padding: 12rpx;
  border-radius: 10rpx;
  background: #eef7ff;
  color: #3178c6;
  font-size: 26rpx;
}

.symptom-row {
  margin-top: 22rpx;
}

.symptom-name {
  font-size: 30rpx;
  color: #2f3a4a;
  margin-bottom: 10rpx;
}

.score-group {
  display: flex;
  gap: 12rpx;
}

.score-item {
  width: 64rpx;  /* 点击区域 >= 30x30px */
  height: 64rpx;
  border-radius: 10rpx;
  border: 1rpx solid #c7d6e8;
  background: #f7fbff;
  color: #4a5b71;
  font-size: 30rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}

.score-item.active {
  background: #dceeff;
  border-color: #5da8ff;
  color: #1f6fc8;
  font-weight: 600;
}

.submit-btn {
  margin-top: 24rpx;
  width: 100%;
  height: 88rpx; /* >= 40px */
  min-width: 200rpx; /* >= 80px */
  border-radius: 14rpx;
  font-size: 32rpx;
  background: #2f8ff7;
  color: #ffffff;
}

.submit-btn[disabled] {
  background: #b9c9dd !important;
  color: #f4f7fb !important;
}
</style>
