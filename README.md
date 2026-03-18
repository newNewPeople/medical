# 术后营养管理小程序（Uniapp + Django）

本仓库提供一套“可直接复用”的完整交付物，覆盖：
- 产品规划文档
- RESTful 接口清单
- Uniapp 前端核心代码
- Django 后端核心代码（模型、接口、中间件、测试）
- 测试用例与阿里云部署指南

## 目录结构

```text
docs/
  01-requirements-v1.0.md
  02-restful-api-list.md
  03-frontend-delivery.md
  04-backend-delivery.md
  05-test-and-deploy.md
frontend/uniapp/
backend/
```

## 快速开始（后端）

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

## 说明

- 生产环境必须将数据库密码、JWT 密钥、AES 密钥改为环境变量。
- 本项目医疗相关功能仅用于辅助管理，不替代医生诊疗决策。
