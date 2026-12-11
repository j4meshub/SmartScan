"""普通部署用户核验或离线导入首次公司 AI 联调的固定网关。"""

import hashlib
import json
import os
import socket
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path("/home/szhzx/smartscan-company-ai-trial-3b3a2617c8ce")
LIBEXEC = Path("/usr/local/libexec/smartscan")
MAP_SHA = "0bf7fbed7bd92c834c0fdd468f6e9929b6551caa8d8598b10433b4c6dac2f304"
MAP_SIZE = 5651
ARCHIVE_SHA = "f9506f8b9b16cf85e3a96741d00e90dceab138c3d7c78d971dd958bb268459ba"
ARCHIVE = "smartscan-ai-gateway-3b3a2617c8ce-linux-amd64.docker.tar"
ARCHIVE_SIZE = 100945920


def checked_file(path, size):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    stream = os.fdopen(fd, "rb")
    info = os.fstat(fd)
    if not (
        stat.S_ISREG(info.st_mode)
        and stat.S_IMODE(info.st_mode) == 0o600
        and info.st_uid == info.st_gid == os.getuid()
        and info.st_nlink == 1
        and info.st_size == size
    ):
        stream.close()
        raise ValueError("暂存对象元数据不符")
    return stream


def sealed_archive(source, target):
    import fcntl

    digest = hashlib.sha256()
    remaining = ARCHIVE_SIZE
    while remaining:
        block = source.read(min(remaining, 1024 * 1024))
        if not block:
            raise ValueError("归档截断")
        digest.update(block)
        target.write(block)
        remaining -= len(block)
    if source.read(1) or digest.hexdigest() != ARCHIVE_SHA:
        raise ValueError("归档摘要不符")
    target.flush()
    fcntl.fcntl(
        target,
        fcntl.F_ADD_SEALS,
        fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL,
    )
    target.seek(0)


def prepare(action):
    import fcntl

    if action not in ("verify", "import") or (socket.gethostname(), os.getuid()) != (
        "ctiecaiserver",
        1000,
    ):
        raise ValueError("调用身份或动作错误")
    info = ROOT.lstat()
    if info.st_mode != stat.S_IFDIR | 0o700 or info.st_uid != 1000 or info.st_gid != 1000:
        raise ValueError("暂存目录异常")
    # 只从固定的 root 管理目录载入已经过现场核验的控制器内容验证逻辑。
    sys.path.insert(0, str(LIBEXEC))
    from smartscan_uatctl import Controller

    with checked_file(ROOT / "candidate-map.json", MAP_SIZE) as manifest:
        fcntl.flock(manifest, fcntl.LOCK_EX | fcntl.LOCK_NB)
        raw = manifest.read()
        if hashlib.sha256(raw).hexdigest() != MAP_SHA:
            raise ValueError("候选映射摘要不符")
        image = json.loads(raw)["gateway"]
        controller = Controller()
        fd = os.memfd_create("smartscan-company-ai", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        with os.fdopen(fd, "w+b") as snapshot, checked_file(ROOT / ARCHIVE, ARCHIVE_SIZE) as src:
            sealed_archive(src, snapshot)
            archive = Path(f"/proc/self/fd/{fd}")
            controller._verify_uploaded_archive(image, image, archive)
            if action == "import":
                tag = image["local_tag"]
                found = controller.runner.run(
                    ["/usr/bin/docker", "image", "ls", "--quiet", "--no-trunc", tag]
                )
                if not found:
                    snapshot.seek(0)
                    subprocess.run(
                        ["/usr/bin/docker", "load"],
                        stdin=snapshot,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=True,
                        timeout=300,
                    )
                controller._inspect_runtime_image(image, image, archive)
    print(json.dumps({"archive": "verified", "runtime_verified": action == "import"}))


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2 or not sys.flags.isolated:
            raise ValueError("仅允许隔离模式和单一固定动作")
        prepare(sys.argv[1])
    except Exception:
        sys.exit("固定网关制品检查失败，保留现场")
