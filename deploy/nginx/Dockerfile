ARG NGINX_BASE_IMAGE
FROM ${NGINX_BASE_IMAGE}

ARG LIBXML2_VERSION=2.13.9-r5

# 基础镜像由工作流固定到Docker Official Images的完整digest；安全更新也固定
# 到已审计的精确APK版本。精确约束无法满足时apk会失败，最终版本再由供应链
# 使用apk list独立核验，避免绑定不同apk-tools版本的info文本格式。
RUN apk add --no-cache --upgrade "libxml2=${LIBXML2_VERSION}"

LABEL org.opencontainers.image.title="SmartScan Web" \
      org.opencontainers.image.description="SmartScan H5、管理后台与内部文件发送入口"

COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/loopback-proxy.conf /etc/nginx/loopback-proxy.conf
COPY apps/h5 /var/www/h5
COPY apps/admin-web /var/www/admin
