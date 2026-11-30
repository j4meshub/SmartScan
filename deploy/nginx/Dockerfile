ARG NGINX_BASE_IMAGE
FROM ${NGINX_BASE_IMAGE}

ARG LIBXML2_VERSION=2.13.9-r2

# 固定修复版本，避免部署前漏洞库更新后仍从可变仓库解析到旧包。
# 若该精确版本从上游仓库消失或被替换，构建必须失败关闭并重新审计。
RUN apk upgrade --no-cache \
    && apk add --no-cache --upgrade "libxml2=${LIBXML2_VERSION}" \
    && test "$(apk info -v libxml2)" = "libxml2-${LIBXML2_VERSION}"

LABEL org.opencontainers.image.title="SmartScan Web" \
      org.opencontainers.image.description="SmartScan H5、管理后台与内部文件发送入口"

COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/loopback-proxy.conf /etc/nginx/loopback-proxy.conf
COPY apps/h5 /var/www/h5
COPY apps/admin-web /var/www/admin
