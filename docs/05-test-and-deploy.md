# 第五步：测试部署

## 5.1 营养监测模块测试用例

| 用例编号 | 测试场景 | 前置条件 | 操作步骤 | 预期结果 | 优先级 |
|---|---|---|---|---|---|
| NM-001 | 症状自评正常提交 | 患者已登录，token有效 | 进入症状页，6项均打分1-5，点击提交 | 返回成功，提示“提交成功”，数据库新增记录 | P0 |
| NM-002 | 症状自评空参数 | 患者已登录 | 提交时缺少 symptom_list 或 user_id | 返回400，提示参数缺失 | P0 |
| NM-003 | 症状评分越界 | 患者已登录 | 某项评分传0或6 | 返回400，提示“评分超出范围” | P0 |
| NM-004 | 同日重复提交 | 当日已有提交记录 | 再次提交同 record_date | 返回400，提示“该日期已提交，请勿重复” | P0 |
| NM-005 | 历史补录回显 | 历史日期已有记录 | 选择该历史日期 | 页面回显历史评分，提交按钮禁用 | P0 |
| NM-006 | 饮食记录正常上传 | 患者已登录 | 上传图片+食物+ONS后提交 | 返回成功，数据正确落库 | P0 |
| NM-007 | 指标趋势查询 | 存在连续7天记录 | 查询近7天趋势 | 返回体重/BMI/评分趋势数据 | P1 |
| NM-008 | token 失效 | token过期/伪造 | 调用任一用户接口 | 返回401并跳转登录 | P0 |
| NM-009 | 越权访问 | 普通患者账号 | 调用 admin-api 导出接口 | 返回403，无数据泄露 | P0 |
| NM-010 | 敏感字段加密入库 | 提交自评和疾病信息 | 检查库中原始字段 | symptom_list/disease_info 非明文，且可解密 | P0 |
| NM-011 | iOS 兼容性 | iOS 微信 | 执行评分、补录、提交流程 | 布局正常，交互无异常 | P1 |
| NM-012 | Android 兼容性 | Android 微信 | 执行评分、补录、提交流程 | 布局正常，交互无异常 | P1 |
| NM-013 | 基础库2.0兼容 | 微信基础库2.0 | 完整走核心流程 | 页面/接口可用 | P1 |
| NM-014 | 基础库2.5兼容 | 微信基础库2.5 | 完整走核心流程 | 页面/接口可用 | P1 |
| NM-015 | 基础库3.0兼容 | 微信基础库3.0 | 完整走核心流程 | 页面/接口可用 | P1 |

### 测试注意事项
- 需验证加密字段入库后是否可解密，并比对解密结果与原始提交一致。
- 需验证日志包含请求ID、接口路径、异常栈，便于审计与排错。
- 需验证接口响应时间（P95）<= 1s、页面首屏 <= 2s。
- 需验证所有用户端接口在无 token 情况下被正确拦截。

---

## 5.2 阿里云服务器部署指南

## A. 前端部署（Uniapp -> 微信小程序）

### A1. 本地打包
```bash
# 安装依赖（如使用 HBuilderX 可在可视化界面执行）
npm install

# 运行到微信开发者工具（示例命令，按项目脚手架调整）
npm run dev:mp-weixin

# 生产构建
npm run build:mp-weixin
```

### A2. 上传微信公众平台
1. 使用微信开发者工具导入 `dist/build/mp-weixin` 目录。  
2. 填写版本号与项目备注，上传。  
3. 在微信公众平台提交审核并发布。

### A3. 小程序域名白名单
- 在微信公众平台 -> 开发管理 -> 开发设置：
  - 配置 `request合法域名`：`https://api.<你的域名>`
  - 必须使用 HTTPS 且证书有效

---

## B. 后端部署（Python3.9 + MySQL8.0 + Nginx + Gunicorn）

### B1. 环境准备（阿里云 ECS）
```bash
sudo apt update
sudo apt install -y python3.9 python3.9-venv python3-pip nginx mysql-server
```

### B2. 创建数据库
```bash
mysql -uroot -p
CREATE DATABASE nutrition_db DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'nutrition_user'@'%' IDENTIFIED BY '替换为强密码';
GRANT ALL PRIVILEGES ON nutrition_db.* TO 'nutrition_user'@'%';
FLUSH PRIVILEGES;
```

### B3. 部署代码
```bash
cd /srv
git clone <你的仓库地址> nutrition-miniapp
cd nutrition-miniapp/backend
python3.9 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -r requirements.txt
```

### B4. 生产环境变量（必须）
```bash
cat > .env <<'EOF'
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=替换为生产密钥
MYSQL_DATABASE=nutrition_db
MYSQL_USER=nutrition_user
MYSQL_PASSWORD=替换为数据库强密码
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
JWT_SECRET_KEY=替换为JWT密钥
AES_SECRET_KEY=替换为AES密钥
CORS_ALLOW_ORIGINS=https://servicewechat.com,https://miniapp.<你的域名>
EOF
```

### B5. 数据库迁移与静态资源
```bash
source .venv/bin/activate
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput
```

### B6. Gunicorn 启动
```bash
source .venv/bin/activate
gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers 4 \
  --timeout 60 \
  --access-logfile /srv/nutrition-miniapp/backend/logs/gunicorn_access.log \
  --error-logfile /srv/nutrition-miniapp/backend/logs/gunicorn_error.log \
  --daemon
```

### B7. Nginx 反向代理
```bash
sudo tee /etc/nginx/sites-available/nutrition.conf > /dev/null <<'EOF'
server {
    listen 80;
    server_name api.<你的域名>;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
EOF
sudo ln -sf /etc/nginx/sites-available/nutrition.conf /etc/nginx/sites-enabled/nutrition.conf
sudo nginx -t
sudo systemctl restart nginx
```

### B8. SSL 配置（Let's Encrypt）
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d api.<你的域名>
sudo certbot renew --dry-run
```

---

## C. 故障排查

### C1. 日志查看
```bash
# Django/Gunicorn
tail -f /srv/nutrition-miniapp/backend/logs/gunicorn_error.log
tail -f /srv/nutrition-miniapp/backend/logs/api.log

# Nginx
sudo tail -f /var/log/nginx/error.log
sudo tail -f /var/log/nginx/access.log
```

### C2. 接口调试
```bash
curl -X POST "https://api.<你的域名>/api/v1/symptom/submit/" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"user_id":1,"record_date":"2026-03-18","symptom_list":{"taste_change":3,"nausea":2,"loss_of_appetite":4,"diarrhea":1,"oral_mucositis":2,"weight_loss":3}}'
```

---

## D. 数据备份策略（MySQL 每日自动备份）

### D1. 备份脚本
```bash
mkdir -p /data/backup/mysql
cat > /usr/local/bin/backup_nutrition_db.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
NOW=$(date +%F_%H%M%S)
BACKUP_DIR="/data/backup/mysql"
DB_NAME="nutrition_db"
DB_USER="nutrition_user"
DB_PASS="替换为数据库密码"

mysqldump -u${DB_USER} -p${DB_PASS} --single-transaction --quick --routines --events ${DB_NAME} \
  | gzip > "${BACKUP_DIR}/${DB_NAME}_${NOW}.sql.gz"

# 保留最近14天
find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz" -mtime +14 -delete
EOF
chmod +x /usr/local/bin/backup_nutrition_db.sh
```

### D2. 定时任务（每天凌晨 2:30）
```bash
crontab -e
# 添加：
30 2 * * * /usr/local/bin/backup_nutrition_db.sh >> /var/log/mysql_backup.log 2>&1
```

### D3. 恢复演练（建议每月一次）
```bash
gunzip < nutrition_db_2026-03-18_023000.sql.gz | mysql -unutrition_user -p nutrition_db
```

---

## 生产环境注意事项
- 必须替换：数据库密码、Django Secret、JWT/AES 密钥。
- 建议开启：数据库最小权限账户、WAF、防暴力破解、审计日志留存。
- 定期执行：漏洞修复、证书续期、备份恢复演练。
