"""格式化工具"""

from datetime import datetime
from typing import Union


def format_size(size_bytes: int) -> str:
    """
    格式化文件大小为人类可读格式

    Args:
        size_bytes: 字节大小

    Returns:
        格式化的大小字符串
    """
    if size_bytes == 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    size = float(size_bytes)
    unit_index = 0

    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1

    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"
    else:
        return f"{size:.2f} {units[unit_index]}"


def format_change_percentage(
    change_percentage: float, include_sign: bool = True
) -> str:
    """
    格式化变化百分比

    Args:
        change_percentage: 变化百分比
        include_sign: 是否包含正负号

    Returns:
        格式化的百分比字符串
    """
    if change_percentage == 0:
        return "0%"

    sign = ""
    if include_sign:
        sign = "+" if change_percentage > 0 else ""

    return f"{sign}{change_percentage:.1f}%"


def format_timestamp(
    timestamp: Union[datetime, str], format_str: str = "%Y-%m-%d %H:%M:%S"
) -> str:
    """
    格式化时间戳

    Args:
        timestamp: 时间戳（datetime对象或ISO字符串）
        format_str: 格式字符串

    Returns:
        格式化的时间字符串
    """
    if isinstance(timestamp, str):
        # 尝试解析ISO格式
        try:
            if timestamp.endswith("Z"):
                timestamp = timestamp[:-1] + "+00:00"
            dt = datetime.fromisoformat(timestamp)
        except ValueError:
            return timestamp  # 如果无法解析，返回原字符串
    else:
        dt = timestamp

    return dt.strftime(format_str)


def format_file_count(count: int, singular: str = "个文件", plural: str = None) -> str:
    """
    格式化文件计数

    Args:
        count: 文件数量
        singular: 单数形式
        plural: 复数形式（如果为None，使用singular）

    Returns:
        格式化的计数字符串
    """
    if plural is None:
        plural = singular

    if count == 0:
        return f"0{singular}"
    elif count == 1:
        return f"1{singular}"
    else:
        return f"{count}{plural}"


def format_duration(seconds: float) -> str:
    """
    格式化持续时间

    Args:
        seconds: 秒数

    Returns:
        格式化的持续时间字符串
    """
    if seconds < 0:
        return "0秒"

    if seconds < 1:
        return f"{seconds * 1000:.0f}毫秒"
    elif seconds < 60:
        return f"{seconds:.1f}秒"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        remaining_seconds = seconds % 60
        return f"{minutes}分{remaining_seconds:.0f}秒"
    else:
        hours = int(seconds // 3600)
        remaining_minutes = int((seconds % 3600) // 60)
        return f"{hours}小时{remaining_minutes}分钟"


def format_status(status: str) -> str:
    """
    格式化状态为中文

    Args:
        status: 状态字符串（PASSED, WARNING, FAILED）

    Returns:
        中文状态字符串
    """
    status_map = {"PASSED": "通过", "WARNING": "警告", "FAILED": "失败"}

    return status_map.get(status.upper(), status)


def format_list_summary(
    items: list, max_display: int = 5, item_name: str = "项"
) -> str:
    """
    格式化列表摘要

    Args:
        items: 项目列表
        max_display: 最多显示的项目数
        item_name: 项目名称

    Returns:
        格式化的列表摘要
    """
    total_count = len(items)

    if total_count == 0:
        return f"无{item_name}"

    if total_count <= max_display:
        items_str = "、".join(str(item) for item in items)
        return f"{total_count}{item_name}：{items_str}"
    else:
        displayed_items = items[:max_display]
        items_str = "、".join(str(item) for item in displayed_items)
        remaining = total_count - max_display
        return f"{total_count}{item_name}：{items_str}等（还有{remaining}{item_name}）"


def truncate_string(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    截断字符串

    Args:
        text: 原始字符串
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的字符串
    """
    if len(text) <= max_length:
        return text

    return text[: max_length - len(suffix)] + suffix
