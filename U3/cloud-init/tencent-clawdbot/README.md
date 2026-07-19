# ============================================================
# uClaw - 腾讯云 Lighthouse Clawdbot 部署指南
# 腾讯云已提供OpenClaw(Clawdbot)官方应用模板
# ============================================================

## 部署步骤

### 1. 创建Lighthouse实例
1. 登录腾讯云: https://console.cloud.tencent.com/lighthouse
2. 点击"新建实例"
3. 选择应用镜像: **AI智能体 > OpenClaw(Clawdbot)**
4. 推荐配置: 2核4G(最低) / 4核8G(推荐)
5. 选择地域(靠近用户)
6. 购买并等待实例创建

### 2. 初始化配置
1. 实例创建完成后，进入实例详情页
2. 点击"应用管理"标签
3. 查看应用首页地址和管理员密码
4. 访问Web Dashboard，配置模型API Key

### 3. 接入模型
推荐优先配置国内模型(成本低):
- 通义千问(DashScope): https://dashscope.console.aliyun.com
- DeepSeek: https://platform.deepseek.com
- 智谱GLM: https://open.bigmodel.cn (GLM-4-Flash免费)

### 4. 接入通信渠道
- 飞书机器人
- 钉钉机器人
- 企业微信
- Telegram
- QQ机器人(通过go-cqhttp)
- WhatsApp

### 5. 与U盘配置同步
将U盘中的Skills目录上传到Lighthouse:
```bash
# 在Lighthouse实例上执行
scp -r /U盘/U3/skills/ root@<实例IP>:/opt/clawdbot/skills/
```

## 成本估算
- Lighthouse 2核4G: 约50-90元/月
- API调用: 使用qwen-flash免费额度，日常使用约0-10元/月
- 总计: 约50-100元/月(24×7在线)
