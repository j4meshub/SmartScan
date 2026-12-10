ARG NGINX_BASE_IMAGE
FROM ${NGINX_BASE_IMAGE}

ARG LIBXML2_VERSION=2.13.9-r5
ARG OPENSSL_RUNTIME_VERSION=3.5.10-r0
ARG BUSYBOX_VERSION=1.37.0-r32

# 基础镜像由工作流固定到Docker Official Images的完整digest；安全更新也固定
# 到已审计的精确APK版本。精确约束无法满足时apk会失败，最终版本再由供应链
# 使用apk list独立核验，避免绑定不同apk-tools版本的info文本格式。
RUN apk add --no-cache --upgrade \
    "libxml2=${LIBXML2_VERSION}" \
    "libcrypto3=${OPENSSL_RUNTIME_VERSION}" \
    "libssl3=${OPENSSL_RUNTIME_VERSION}" \
    "busybox=${BUSYBOX_VERSION}" \
    "busybox-binsh=${BUSYBOX_VERSION}" \
    "ssl_client=${BUSYBOX_VERSION}"

# 主 Web 的 Nginx worker 仍使用镜像内置 UID 101，但只通过固定补充组
# 读取宿主机上由 API/Worker（10001:10001）创建的业务文件。数据目录在
# Compose 中保持只读挂载；loopback-proxy 继续由 Compose 固定为 101:101，
# 使用独立配置且不挂载业务数据。
RUN addgroup -S -g 10001 smartscan-data

LABEL org.opencontainers.image.title="SmartScan Web" \
      org.opencontainers.image.description="SmartScan H5、管理后台与内部文件发送入口"

COPY deploy/nginx/nginx.conf /etc/nginx/nginx.conf
COPY deploy/nginx/loopback-proxy.conf /etc/nginx/loopback-proxy.conf
COPY apps/h5 /var/www/h5
COPY apps/admin-web /var/www/admin
