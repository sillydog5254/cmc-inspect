#!/usr/bin/env python3
"""创建示例软件包脚本"""

import os
import shutil
import zipfile
from pathlib import Path


def create_sample_packages():
    """创建示例软件包文件"""

    # 清理现有文件
    for item in Path(".").glob("*.zip"):
        item.unlink()
    for item in Path(".").glob("package_*"):
        if item.is_dir():
            shutil.rmtree(item)

    # 创建第一个示例软件包 - v1.0
    print("创建 example-package-v1.0...")
    os.makedirs("package_v1", exist_ok=True)

    with open("package_v1/app.py", "w", encoding="utf-8") as f:
        f.write("""# 应用主程序
def main():
    print("Hello World v1.0")
    return "success"

if __name__ == "__main__":
    main()
""")

    with open("package_v1/config.ini", "w", encoding="utf-8") as f:
        f.write("""[settings]
version=1.0
debug=false
max_connections=100
""")

    with open("package_v1/README.txt", "w", encoding="utf-8") as f:
        f.write("""这是一个示例软件包 v1.0
包含基础功能：
- 主程序模块
- 配置文件
- 说明文档
""")

    # 创建v1.0的ZIP包
    with zipfile.ZipFile("example-package-v1.0.zip", "w") as zf:
        for root, dirs, files in os.walk("package_v1"):
            for file in files:
                file_path = os.path.join(root, file)
                archive_name = os.path.relpath(file_path, "package_v1")
                zf.write(file_path, archive_name)

    print(
        f"创建了 example-package-v1.0.zip ({os.path.getsize('example-package-v1.0.zip')} bytes)"
    )

    # 创建第二个示例软件包 - v2.0 (更大，有更多文件)
    print("创建 example-package-v2.0...")
    os.makedirs("package_v2", exist_ok=True)
    os.makedirs("package_v2/utils", exist_ok=True)
    os.makedirs("package_v2/data", exist_ok=True)

    with open("package_v2/app.py", "w", encoding="utf-8") as f:
        f.write("""# 应用主程序 v2.0
from utils.helper import get_version
from utils.logger import log_message

def main():
    version = get_version()
    log_message(f"启动应用 {version}")
    print(f"Hello World v{version}")
    return "success"

if __name__ == "__main__":
    main()
""")

    with open("package_v2/utils/__init__.py", "w", encoding="utf-8") as f:
        f.write("# 工具模块\n")

    with open("package_v2/utils/helper.py", "w", encoding="utf-8") as f:
        f.write("""# 辅助函数
def get_version():
    return "2.0"

def format_output(message):
    return f"[APP] {message}"
""")

    with open("package_v2/utils/logger.py", "w", encoding="utf-8") as f:
        f.write("""# 日志模块
import datetime

def log_message(message):
    timestamp = datetime.datetime.now().isoformat()
    print(f"[{timestamp}] {message}")
""")

    with open("package_v2/config.ini", "w", encoding="utf-8") as f:
        f.write("""[settings]
version=2.0
debug=true
max_connections=200
log_level=INFO

[database]
host=localhost
port=5432
name=myapp
""")

    with open("package_v2/data/sample.json", "w", encoding="utf-8") as f:
        f.write(
            """{"name": "sample data", "version": "2.0", "items": [1, 2, 3, 4, 5]}"""
        )

    with open("package_v2/README.txt", "w", encoding="utf-8") as f:
        f.write("""这是一个示例软件包 v2.0
包含增强功能：
- 模块化的主程序
- 工具模块(helper, logger)
- 数据文件
- 更详细的配置

新增内容：
+ utils/helper.py
+ utils/logger.py  
+ data/sample.json
+ 更多配置选项
""")

    # 创建v2.0的ZIP包
    with zipfile.ZipFile("example-package-v2.0.zip", "w") as zf:
        for root, dirs, files in os.walk("package_v2"):
            for file in files:
                file_path = os.path.join(root, file)
                archive_name = os.path.relpath(file_path, "package_v2")
                zf.write(file_path, archive_name)

    print(
        f"创建了 example-package-v2.0.zip ({os.path.getsize('example-package-v2.0.zip')} bytes)"
    )

    # 创建第三个示例软件包 - v2.1 (包含禁止文件)
    print("创建 example-package-v2.1...")
    os.makedirs("package_v2_1", exist_ok=True)
    os.makedirs("package_v2_1/utils", exist_ok=True)
    os.makedirs("package_v2_1/data", exist_ok=True)

    # 复制v2.0的文件
    shutil.copytree("package_v2", "package_v2_1", dirs_exist_ok=True)

    # 添加一些禁止的文件
    with open("package_v2_1/debug.log", "w", encoding="utf-8") as f:
        f.write("DEBUG LOG - 这个文件不应该包含在发布包中\n")

    with open("package_v2_1/temp.tmp", "w", encoding="utf-8") as f:
        f.write("临时文件内容\n")

    with open("package_v2_1/config.ini", "w", encoding="utf-8") as f:
        f.write("""[settings]
version=2.1
debug=false
max_connections=250
log_level=WARN

[database]
host=localhost
port=5432
name=myapp
""")

    # 创建v2.1的ZIP包
    with zipfile.ZipFile("example-package-v2.1.zip", "w") as zf:
        for root, dirs, files in os.walk("package_v2_1"):
            for file in files:
                file_path = os.path.join(root, file)
                archive_name = os.path.relpath(file_path, "package_v2_1")
                zf.write(file_path, archive_name)

    print(
        f"创建了 example-package-v2.1.zip ({os.path.getsize('example-package-v2.1.zip')} bytes)"
    )

    # 清理临时目录
    shutil.rmtree("package_v1")
    shutil.rmtree("package_v2")
    shutil.rmtree("package_v2_1")

    print("\n示例软件包创建完成!")
    print("文件列表:")
    for zip_file in sorted(Path(".").glob("*.zip")):
        size = zip_file.stat().st_size
        print(f"  {zip_file.name}: {size} bytes")


if __name__ == "__main__":
    create_sample_packages()
