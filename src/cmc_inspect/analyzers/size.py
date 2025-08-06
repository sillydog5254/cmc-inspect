"""软件包大小分析器"""

from typing import Any, Dict

from ..models.analysis_result import StatusType
from ..models.package_info import PackageInfo
from .base import BaseAnalyzer


class SizeAnalyzer(BaseAnalyzer):
    """软件包大小分析器"""

    async def analyze(self, package_info: PackageInfo) -> Dict[str, Any]:
        """
        分析单个软件包的大小

        Args:
            package_info: 软件包信息

        Returns:
            包含大小信息的分析结果
        """
        self._validate_package_info(package_info)

        size_bytes = package_info.size_bytes
        size_mb = round(size_bytes / (1024 * 1024), 2)
        size_kb = round(size_bytes / 1024, 2)

        result = {
            "size_bytes": size_bytes,
            "size_kb": size_kb,
            "size_mb": size_mb,
            "package_path": str(package_info.file_path),
            "formatted_size": self._format_size(size_bytes),
        }

        result.update(self._get_analysis_metadata(package_info))
        return result

    async def compare(
        self, current: PackageInfo, previous: PackageInfo
    ) -> Dict[str, Any]:
        """
        比较两个版本的软件包大小

        Args:
            current: 当前版本软件包信息
            previous: 前一版本软件包信息

        Returns:
            大小比较结果
        """
        self._validate_package_info(current)
        self._validate_package_info(previous)

        current_size = current.size_bytes
        previous_size = previous.size_bytes

        # 计算变化百分比
        if previous_size == 0:
            change_percentage = 100.0 if current_size > 0 else 0.0
        else:
            change_percentage = ((current_size - previous_size) / previous_size) * 100

        # 计算绝对变化
        size_change_bytes = current_size - previous_size

        # 确定状态
        status = self._determine_size_status(change_percentage)

        return {
            "status": status,
            "current_size_bytes": current_size,
            "previous_size_bytes": previous_size,
            "change_percentage": round(change_percentage, 2),
            "size_change_bytes": size_change_bytes,
            "threshold_percentage": self.config.size_threshold_percentage,
            "warning_threshold_percentage": self.config.size_warning_threshold_percentage,
            "current_formatted_size": self._format_size(current_size),
            "previous_formatted_size": self._format_size(previous_size),
            "change_description": self._get_change_description(
                change_percentage, size_change_bytes
            ),
        }

    def _determine_size_status(self, change_percentage: float) -> StatusType:
        """
        根据变化百分比确定状态

        Args:
            change_percentage: 变化百分比

        Returns:
            状态类型
        """
        abs_change = abs(change_percentage)

        if abs_change > self.config.size_threshold_percentage:
            return "FAILED"
        elif abs_change > self.config.size_warning_threshold_percentage:
            return "WARNING"
        else:
            return "PASSED"

    def _format_size(self, size_bytes: int) -> str:
        """
        格式化文件大小

        Args:
            size_bytes: 字节大小

        Returns:
            格式化的大小字符串
        """
        if size_bytes == 0:
            return "0 B"

        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(size_bytes)
        unit_index = 0

        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1

        if unit_index == 0:
            return f"{int(size)} {units[unit_index]}"
        else:
            return f"{size:.2f} {units[unit_index]}"

    def _get_change_description(
        self, change_percentage: float, size_change_bytes: int
    ) -> str:
        """
        获取变化描述

        Args:
            change_percentage: 变化百分比
            size_change_bytes: 大小变化（字节）

        Returns:
            变化描述字符串
        """
        if change_percentage == 0:
            return "大小无变化"

        direction = "增加" if change_percentage > 0 else "减少"
        formatted_change = self._format_size(abs(size_change_bytes))

        return f"大小{direction} {formatted_change} ({change_percentage:+.1f}%)"
