ARG NGINX_BASE_IMAGE
FROM ${NGINX_BASE_IMAGE}

ARG LIBXML2_MIN_VERSION=2.13.9-r2

# 基础镜像由工作流固定到Docker Official Images的完整digest；不在构建时从
# 可变APK仓库替换运行库。构建必须证明固定基础层已经包含修复版本或更高版本。
RUN installed="$(apk info -v libxml2 | sed 's/^libxml2-//')" \
    && test -n "${installed}" \
    && test "$(apk version -t "${installed}" "${LIBXML2_MIN_VERSION}")" != "<"

LABEL org.opencontainers.image.title="SmartScan Web" \
      org.opencontainers.image.description="SmartScan H5、管理后台与内部文件发送入口"

COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/loopback-proxy.conf /etc/nginx/loopback-proxy.conf
COPY apps/h5 /var/www/h5
COPY apps/admin-web /var/www/admin
