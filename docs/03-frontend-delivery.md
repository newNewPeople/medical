# 第三步：前端开发交付说明（Uniapp）

## 1. 已交付文件

| 文件 | 说明 |
|---|---|
| `frontend/uniapp/main.js` | 全局挂载请求工具、auth 检查、全局变量 |
| `frontend/uniapp/pages.json` | 路由与 tabBar（首页/医护咨询/食谱推荐/我的） |
| `frontend/uniapp/manifest.json` | 微信小程序配置（基础库2.0+、权限申请） |
| `frontend/uniapp/utils/request.js` | 请求封装（token、异常处理、加载状态） |
| `frontend/uniapp/utils/auth.js` | 登录授权、token 7天有效、刷新与校验 |
| `frontend/uniapp/pages/symptom-evaluation/symptom-evaluation.vue` | 症状自评核心页完整实现 |

## 2. 症状自评页交互说明

1. **评分完整性控制**  
   - 6类症状任意一项未评分，提交按钮自动禁用。
2. **历史补录与重复提交控制**  
   - 用户切换日期后调用 `GET /api/v1/symptom/detail/` 查询；  
   - 若当日已提交：回显评分 + 提交按钮禁用 + 显示提示文案。
3. **提交反馈**  
   - 提交时显示全局加载动画；  
   - 成功提示“提交成功”；  
   - 失败提示后端消息（如“评分超出范围”）。
4. **中老年适配**  
   - 字体不低于 14px；  
   - 评分点击区域 >= 30px * 30px；  
   - 按钮尺寸 >= 80px * 40px；  
   - 配色采用低刺激柔和方案。

## 3. 可替换配置项

- `main.js` / `request.js` / `auth.js` 中的 `https://api.your-domain.com`
- `manifest.json` 中 `appid` 与 `mp-weixin.appid`
- 登录页示例中的 mock token（需替换为真实登录流程）
