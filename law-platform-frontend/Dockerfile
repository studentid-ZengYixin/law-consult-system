# 法律咨询平台 - 前端服务镜像（多阶段构建）
# 阶段1：Node 构建静态资源
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
# 使用 npmmirror 加速国内安装；海外环境可去掉 --registry
RUN npm ci --registry=https://registry.npmmirror.com
COPY . .
RUN npm run build

# 阶段2：nginx 托管静态资源 + 反向代理后端
FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
