# 第四步：后端开发交付说明（Django 4.2）

## 1. 数据模型（models.py）

- 文件：`backend/apps/core/models.py`
- 已包含核心表：
  - `User`
  - `SymptomEvaluation`
  - `DietRecord`
  - `KnowledgeContent`
  - `Consultation`

### 关键实现点
1. **敏感字段 AES 加密存储**  
   - `User.disease_info_encrypted`
   - `SymptomEvaluation.symptom_list_encrypted`
2. **外键保护**  
   - 所有关联外键均为 `on_delete=models.PROTECT`
3. **索引优化**  
   - `create_time` 索引
   - 关联 `user` 字段索引
4. **时间戳自动维护**  
   - `create_time` / `update_time`

## 2. 症状自评提交接口

- 路径：`POST /api/v1/symptom/submit/`
- 文件：
  - `backend/apps/symptom/views.py`
  - `backend/apps/symptom/serializers.py`
  - `backend/apps/symptom/urls.py`
  - `backend/utils/encrypt.py`
  - `backend/apps/symptom/tests.py`

### 已满足要求
- token 校验（JWT）
- 参数校验（字段完整性、评分范围、补录日期范围）
- 重复提交校验（`user_id + record_date` 唯一）
- AES 加密入库（模型 setter 自动加密）
- 统一响应格式（`{"code","msg","data"}`）
- 异常码：
  - 400 参数错误
  - 401 token 失效
  - 500 服务器异常
- 接口调用与异常日志记录

## 3. 全局配置

- `backend/config/settings.py`
  - MySQL 配置
  - CORS 允许小程序域名
  - JWT 有效期 7 天
  - AES 密钥配置
  - 日志按天切割
- `backend/config/middleware.py`
  - 跨域处理
  - token 校验
  - 请求日志
- `backend/config/urls.py`
  - 前台：`/api/v1/`
  - 后台：`/admin-api/v1/`
- `backend/utils/response.py`
  - 统一成功/失败响应

## 4. 运行准备（示例）

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

> 生产环境请将数据库密码、JWT/AES 密钥改为环境变量，不要硬编码。
