ARG NGINX_BASE_IMAGE
FROM ${NGINX_BASE_IMAGE}

ARG LIBXML2_VERSION=2.13.9-r5

# 基础镜像由工作流固定到Docker Official Images的完整digest；安全更新也固定
# 到已审计的精确APK版本。版本从上游仓库消失或发生替换时必须失败关闭。
RUN apk add --no-cache --upgrade "libxml2=${LIBXML2_VERSION}" \
    && apk info -v libxml2 \
    | grep -Eq "^libxml2-${LIBXML2_VERSION}([[:space:]]|$)"

LABEL org.opencontainers.image.title="SmartScan Web" \
      org.opencontainers.image.description="SmartScan H5、管理后台与内部文件发送入口"

COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/loopback-proxy.conf /etc/nginx/loopback-proxy.conf
COPY apps/h5 /var/www/h5
COPY apps/admin-web /var/www/admin
