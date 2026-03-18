# 术后营养管理小程序 V1.0 RESTful 接口清单

> 统一约束  
> 1) 返回格式：`application/json`  
> 2) 统一响应：`{"code": 0, "msg": "ok", "data": {}}`（0=成功，非0=失败）  
> 3) 鉴权：除登录/公开科普外，用户端接口均需 `Authorization: Bearer <token>`  
> 4) 脱敏：手机号、证件号、医生联系方式默认脱敏  

## 1. 通用请求头

| Header | 必填 | 示例 | 说明 |
|---|---|---|---|
| Content-Type | 是 | application/json | 请求体格式 |
| Authorization | 否/是 | Bearer eyJ... | Token，游客接口可不传 |
| X-Client-Type | 否 | wechat-miniapp | 客户端标识 |
| X-Request-Id | 否 | 9d8f... | 请求链路追踪ID |

---

## 2. 营养监测模块

| 是否核心 | 接口名称 | 路径 | 方法 | 权限 |
|---|---|---|---|---|
| P0 | 症状自评提交 | `/api/v1/symptom/submit/` | POST | 患者 |
| P0 | 症状自评详情（按日期） | `/api/v1/symptom/detail/` | GET | 患者 |
| P0 | 饮食记录上传 | `/api/v1/diet-records/` | POST | 患者 |
| P1 | 饮食记录查询 | `/api/v1/diet-records/` | GET | 患者 |
| P1 | 指标趋势查询 | `/api/v1/metrics/trend/` | GET | 患者、医护 |

### 2.1 症状自评提交（P0）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| user_id | int | 是 | 患者ID |
| symptom_list | object | 是 | 6类症状评分对象 |
| symptom_list.taste_change | int | 是 | 味觉改变，1-5 |
| symptom_list.nausea | int | 是 | 恶心，1-5 |
| symptom_list.loss_of_appetite | int | 是 | 食欲不振，1-5 |
| symptom_list.diarrhea | int | 是 | 腹泻，1-5 |
| symptom_list.oral_mucositis | int | 是 | 口腔黏膜反应，1-5 |
| symptom_list.weight_loss | int | 是 | 体重下降，1-5 |
| record_date | string(date) | 否 | 补录日期，默认当天 |

**响应参数**

| 字段 | 类型 | 说明 |
|---|---|---|
| code | int | 0 成功，其他失败 |
| msg | string | 返回提示 |
| data.evaluation_id | int | 自评记录ID |
| data.record_date | string | 记录日期 |
| data.total_score | int | 总分 |
| data.recipe_recommendation | array | 推荐食谱标签列表 |

**状态码/错误提示**

| HTTP状态 | 业务码 | 提示 |
|---|---|---|
| 200 | 0 | 提交成功 |
| 400 | 1001 | 参数缺失 |
| 400 | 1002 | 评分超出范围 |
| 400 | 1003 | 当日已提交，请勿重复 |
| 401 | 2001 | token 失效或未登录 |
| 500 | 9000 | 服务器异常 |

### 2.2 饮食记录上传（P0）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| user_id | int | 是 | 患者ID |
| record_date | string(date) | 是 | 记录日期 |
| meal_type | string | 是 | breakfast/lunch/dinner/snack |
| food_items | array[string] | 是 | 食物列表 |
| food_image_url | string | 否 | 餐食图片URL |
| ons_info | string | 否 | 口服营养补充剂信息 |
| remark | string | 否 | 备注 |

**响应参数**

| 字段 | 类型 | 说明 |
|---|---|---|
| data.record_id | int | 饮食记录ID |
| data.saved_at | string(datetime) | 保存时间 |

---

## 3. 知识推送模块

| 是否核心 | 接口名称 | 路径 | 方法 | 权限 |
|---|---|---|---|---|
| P0 | 科普内容列表查询 | `/api/v1/knowledge/contents/` | GET | 游客/患者 |
| P0 | 科普内容详情 | `/api/v1/knowledge/contents/{id}/` | GET | 游客/患者 |
| P1 | 内容浏览上报 | `/api/v1/knowledge/behaviors/` | POST | 患者 |
| P2 | 收藏/取消收藏 | `/api/v1/knowledge/favorites/` | POST/DELETE | 患者 |

### 3.1 科普内容列表查询（P0）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| page | int | 否 | 页码，默认1 |
| page_size | int | 否 | 默认10，最大50 |
| content_type | string | 否 | video/article |
| category | string | 否 | 分类标签 |
| keyword | string | 否 | 模糊搜索 |

**响应参数**

| 字段 | 类型 | 说明 |
|---|---|---|
| data.list | array | 内容列表 |
| data.list[].id | int | 内容ID |
| data.list[].title | string | 标题 |
| data.list[].content_type | string | 类型 |
| data.list[].cover_url | string | 封面图 |
| data.list[].publish_time | string(datetime) | 发布时间 |
| data.pagination | object | 分页信息 |

---

## 4. 医护咨询模块

| 是否核心 | 接口名称 | 路径 | 方法 | 权限 |
|---|---|---|---|---|
| P0 | 咨询提交 | `/api/v1/consultations/` | POST | 患者 |
| P1 | 咨询回复 | `/api/v1/consultations/{id}/reply/` | POST | 医护 |
| P1 | 咨询列表 | `/api/v1/consultations/` | GET | 患者/医护 |
| P1 | 微信群入口配置查询 | `/api/v1/consultations/group-entry/` | GET | 患者 |

### 4.1 咨询提交（P0）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| user_id | int | 是 | 患者ID |
| content | string | 是 | 咨询内容（1-1000字） |
| image_urls | array[string] | 否 | 附件图片 |
| contact_time_preference | string | 否 | 联系时段偏好 |

**响应参数**

| 字段 | 类型 | 说明 |
|---|---|---|
| data.consultation_id | int | 咨询单ID |
| data.status | string | pending/replied/closed |
| data.created_at | string(datetime) | 创建时间 |

### 4.2 咨询回复（P1）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| reply_content | string | 是 | 回复内容 |
| suggestion_tags | array[string] | 否 | 建议标签（饮食/复诊等） |

**状态码/错误提示（示例）**

| HTTP状态 | 业务码 | 提示 |
|---|---|---|
| 200 | 0 | 回复成功 |
| 400 | 1101 | 参数错误 |
| 403 | 2103 | 无医护权限 |
| 404 | 1404 | 咨询单不存在 |

---

## 5. 我的模块

| 是否核心 | 接口名称 | 路径 | 方法 | 权限 |
|---|---|---|---|---|
| P0 | 用户信息查询 | `/api/v1/me/profile/` | GET | 患者/医护 |
| P0 | 用户信息修改 | `/api/v1/me/profile/` | PUT | 患者/医护 |
| P0 | 疾病信息修改 | `/api/v1/me/disease-info/` | PUT | 患者 |
| P1 | 健康档案查询 | `/api/v1/me/health-records/` | GET | 患者 |

### 5.1 用户信息修改（P0）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| nickname | string | 否 | 昵称 |
| gender | string | 否 | male/female/unknown |
| age | int | 否 | 年龄 |
| phone | string | 否 | 手机号（前端校验） |
| avatar_url | string | 否 | 头像地址 |

**响应参数**

| 字段 | 类型 | 说明 |
|---|---|---|
| data.user_id | int | 用户ID |
| data.updated_at | string(datetime) | 更新时间 |

---

## 6. 后台管理模块（/admin-api/v1）

| 是否核心 | 接口名称 | 路径 | 方法 | 权限 |
|---|---|---|---|---|
| P0 | 患者列表查询 | `/admin-api/v1/patients/` | GET | 管理员/医护 |
| P0 | 内容创建 | `/admin-api/v1/knowledge/contents/` | POST | 管理员 |
| P0 | 内容发布/下线 | `/admin-api/v1/knowledge/contents/{id}/status/` | PATCH | 管理员 |
| P1 | 患者数据批量导出 | `/admin-api/v1/patients/export/` | POST | 管理员 |
| P1 | 导出任务状态查询 | `/admin-api/v1/export-tasks/{task_id}/` | GET | 管理员 |

### 6.1 患者数据批量导出（P1）

**请求参数**

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| start_date | string(date) | 是 | 开始日期 |
| end_date | string(date) | 是 | 结束日期 |
| disease_type | string | 否 | 胃癌/结直肠癌 |
| fields | array[string] | 否 | 指定导出字段 |

**响应参数**

| 字段 | 类型 | 说明 |
|---|---|---|
| data.task_id | string | 异步任务ID |
| data.status | string | pending/running/success/failed |

**状态码/错误提示（示例）**

| HTTP状态 | 业务码 | 提示 |
|---|---|---|
| 202 | 0 | 导出任务已创建 |
| 400 | 1201 | 日期范围不合法 |
| 403 | 2203 | 无管理员权限 |
| 500 | 9200 | 导出任务创建失败 |

---

## 7. 权限矩阵（摘要）

| 接口域 | 游客 | 患者 | 医护 | 管理员 |
|---|---|---|---|---|
| `/api/v1/knowledge/contents/`（GET） | ✅ | ✅ | ✅ | ✅ |
| `/api/v1/symptom/*` | ❌ | ✅ | ✅（只读） | ✅（只读） |
| `/api/v1/consultations/*` | ❌ | ✅ | ✅ | ✅ |
| `/api/v1/me/*` | ❌ | ✅ | ✅ | ✅ |
| `/admin-api/v1/*` | ❌ | ❌ | 部分✅ | ✅ |

---

## 8. 安全约束补充
- 所有用户端接口强制 token 校验（登录、验证码等白名单除外）。
- 所有写接口记录审计日志（操作人、时间、IP、请求ID）。
- 响应敏感字段脱敏示例：`138****8899`。
- 文件上传需校验后缀、大小与内容类型，防止恶意脚本上传。
