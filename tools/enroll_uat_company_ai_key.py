"""在 UAT 的人工 SSH 终端首次录入公司网关密钥。"""

import getpass
import os
import sys
import warnings


def enroll(directory: int) -> None:
    info = os.fstat(directory)
    if info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError("UAT 配置目录所有者或权限异常")
    name = "company-ai-key.env"
    try:
        os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        pass
    else:
        raise FileExistsError
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        value = getpass.getpass("公司 AI Key（隐藏输入）：")
    if not 1 <= len(value) <= 8192 or not all(33 <= ord(c) <= 126 for c in value):
        raise ValueError("Key 长度或字符格式错误")
    fd = os.open(
        name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory
    )
    with os.fdopen(fd, "wb") as dest:
        os.fchmod(dest.fileno(), 0o600)
        os.fchown(dest.fileno(), 0, 0)
        dest.write(b"COMPANY_VISION_API_KEY=" + value.encode("ascii") + b"\n")
        dest.flush()
        os.fsync(dest.fileno())
    os.fsync(directory)


def main() -> int:
    if len(sys.argv) != 1 or os.name != "posix" or os.geteuid() != 0 or not sys.stdin.isatty():
        print("须在服务器人工 root 终端中无参数执行", file=sys.stderr)
        return 1
    try:
        directory = os.open("/etc/smartscan/uat", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            enroll(directory)
        finally:
            os.close(directory)
    except (OSError, ValueError, EOFError, getpass.GetPassWarning, KeyboardInterrupt):
        print("录入未完成。请核对目录或已有文件状态。", file=sys.stderr)
        return 1
    print("公司 AI Key 已写入专用文件，权限 0600")
    return 0


if __name__ == "__main__":
    sys.exit(main())
