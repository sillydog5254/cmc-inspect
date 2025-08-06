"""文件操作工具"""

from pathlib import Path
from typing import List, Optional, Tuple


def calculate_directory_size(directory_path: str) -> int:
    """
    计算目录总大小

    Args:
        directory_path: 目录路径

    Returns:
        目录总大小（字节）
    """
    total_size = 0
    directory = Path(directory_path)

    if not directory.exists():
        return 0

    for file_path in directory.rglob("*"):
        if file_path.is_file():
            try:
                total_size += file_path.stat().st_size
            except (OSError, IOError):
                # 忽略无法访问的文件
                continue

    return total_size


def get_file_list(
    directory_path: str, include_hidden: bool = False
) -> List[Tuple[str, int, bool]]:
    """
    获取目录中的文件列表

    Args:
        directory_path: 目录路径
        include_hidden: 是否包含隐藏文件

    Returns:
        文件列表，每个元素是(相对路径, 大小, 是否为目录)的元组
    """
    file_list = []
    directory = Path(directory_path)

    if not directory.exists():
        return file_list

    for file_path in directory.rglob("*"):
        # 跳过隐藏文件（如果不包含隐藏文件）
        if not include_hidden and any(part.startswith(".") for part in file_path.parts):
            continue

        try:
            relative_path = file_path.relative_to(directory)
            is_dir = file_path.is_dir()
            size = 0 if is_dir else file_path.stat().st_size

            file_list.append((str(relative_path), size, is_dir))
        except (OSError, IOError, ValueError):
            # 忽略无法访问的文件或路径错误
            continue

    return sorted(file_list)


def get_file_count(
    directory_path: str, include_hidden: bool = False
) -> Tuple[int, int]:
    """
    获取目录中的文件和目录数量

    Args:
        directory_path: 目录路径
        include_hidden: 是否包含隐藏文件

    Returns:
        (文件数量, 目录数量)的元组
    """
    file_count = 0
    dir_count = 0
    directory = Path(directory_path)

    if not directory.exists():
        return 0, 0

    for file_path in directory.rglob("*"):
        # 跳过隐藏文件（如果不包含隐藏文件）
        if not include_hidden and any(part.startswith(".") for part in file_path.parts):
            continue

        try:
            if file_path.is_dir():
                dir_count += 1
            else:
                file_count += 1
        except OSError:
            # 忽略无法访问的文件
            continue

    return file_count, dir_count


def find_files_by_pattern(directory_path: str, pattern: str) -> List[str]:
    """
    根据模式查找文件

    Args:
        directory_path: 目录路径
        pattern: 文件模式（支持通配符）

    Returns:
        匹配的文件路径列表
    """
    import fnmatch

    matching_files = []
    directory = Path(directory_path)

    if not directory.exists():
        return matching_files

    for file_path in directory.rglob("*"):
        if file_path.is_file():
            relative_path = str(file_path.relative_to(directory))
            if fnmatch.fnmatch(relative_path, pattern):
                matching_files.append(relative_path)

    return sorted(matching_files)


def safe_remove_directory(directory_path: str) -> bool:
    """
    安全删除目录

    Args:
        directory_path: 目录路径

    Returns:
        是否删除成功
    """
    import shutil

    try:
        directory = Path(directory_path)
        if directory.exists() and directory.is_dir():
            shutil.rmtree(directory)
        return True
    except (OSError, IOError):
        return False


def ensure_directory_exists(directory_path: str) -> bool:
    """
    确保目录存在

    Args:
        directory_path: 目录路径

    Returns:
        是否成功创建或目录已存在
    """
    try:
        directory = Path(directory_path)
        directory.mkdir(parents=True, exist_ok=True)
        return True
    except OSError:
        return False


def get_file_extension(file_path: str) -> Optional[str]:
    """
    获取文件扩展名

    Args:
        file_path: 文件路径

    Returns:
        文件扩展名（不包含点），如果没有扩展名则返回None
    """
    ext = Path(file_path).suffix
    return ext[1:] if ext else None


def is_text_file(file_path: str, max_check_bytes: int = 1024) -> bool:
    """
    检查文件是否为文本文件

    Args:
        file_path: 文件路径
        max_check_bytes: 检查的最大字节数

    Returns:
        是否为文本文件
    """
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(max_check_bytes)

        # 检查是否包含null字节（二进制文件的特征）
        if b"\x00" in chunk:
            return False

        # 尝试解码为UTF-8
        try:
            chunk.decode("utf-8")
            return True
        except UnicodeDecodeError:
            # 尝试其他编码
            encodings = ["latin-1", "gbk", "big5"]
            for encoding in encodings:
                try:
                    chunk.decode(encoding)
                    return True
                except UnicodeDecodeError:
                    continue

            return False

    except (OSError, IOError):
        return False
