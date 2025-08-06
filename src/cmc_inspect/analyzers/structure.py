"""目录结构分析器"""

import fnmatch
import os
from pathlib import Path
from typing import Any, Dict, List, Set

from ..models.analysis_result import StatusType
from ..models.package_info import DirectoryStructure, FileEntry, PackageInfo
from .base import BaseAnalyzer


class StructureAnalyzer(BaseAnalyzer):
    """目录结构分析器"""

    async def analyze(self, package_info: PackageInfo) -> DirectoryStructure:
        """
        分析单个软件包的目录结构

        Args:
            package_info: 软件包信息

        Returns:
            目录结构信息

        Raises:
            ValueError: 当软件包未解压或路径不存在时
        """
        self._validate_package_info(package_info)

        if not package_info.extracted_path or not package_info.extracted_path.exists():
            raise ValueError(f"软件包未解压或路径不存在: {package_info.extracted_path}")

        files = []
        directories = []
        total_size = 0

        # 遍历目录结构
        for root, dirs, filenames in os.walk(package_info.extracted_path):
            root_path = Path(root)
            relative_root = root_path.relative_to(package_info.extracted_path)

            # 添加目录（跳过根目录）
            if str(relative_root) != ".":
                directories.append(str(relative_root))

            # 添加文件
            for filename in filenames:
                file_path = root_path / filename
                relative_path = file_path.relative_to(package_info.extracted_path)

                try:
                    size = file_path.stat().st_size if file_path.exists() else 0
                    total_size += size

                    files.append(
                        FileEntry(
                            path=str(file_path),
                            size_bytes=size,
                            is_directory=False,
                            relative_path=str(relative_path),
                        )
                    )
                except (OSError, IOError) as e:
                    # 如果无法读取文件信息，记录但继续处理
                    print(f"警告：无法读取文件 {file_path}: {e}")
                    files.append(
                        FileEntry(
                            path=str(file_path),
                            size_bytes=0,
                            is_directory=False,
                            relative_path=str(relative_path),
                        )
                    )

        return DirectoryStructure(
            total_files=len(files),
            total_directories=len(directories),
            total_size_bytes=total_size,
            files=files,
            directories=directories,
        )

    async def compare(
        self, current: PackageInfo, previous: PackageInfo
    ) -> Dict[str, Any]:
        """
        比较两个版本的目录结构

        Args:
            current: 当前版本软件包信息
            previous: 前一版本软件包信息

        Returns:
            结构比较结果
        """
        # 分析两个版本的结构
        current_structure = await self.analyze(current)
        previous_structure = await self.analyze(previous)

        # 获取文件路径集合
        current_files = {f.relative_path for f in current_structure.files}
        previous_files = {f.relative_path for f in previous_structure.files}

        # 计算变化
        added_files = list(current_files - previous_files)
        deleted_files = list(previous_files - current_files)

        # 检查禁止的文件
        forbidden_files = self._check_forbidden_files(current_files)

        # 获取目录变化
        current_dirs = set(current_structure.directories)
        previous_dirs = set(previous_structure.directories)
        added_dirs = list(current_dirs - previous_dirs)
        deleted_dirs = list(previous_dirs - current_dirs)

        # 确定状态
        status = self._determine_structure_status(
            added_files, deleted_files, forbidden_files
        )

        # 生成详细的变化信息
        detailed_changes = self._generate_detailed_changes(
            current_structure,
            previous_structure,
            added_files,
            deleted_files,
            added_dirs,
            deleted_dirs,
        )

        return {
            "status": status,
            "added_files": added_files[: self.config.max_listed_files],  # 限制输出数量
            "deleted_files": deleted_files[: self.config.max_listed_files],
            "forbidden_files": forbidden_files,
            "added_directories": added_dirs[: self.config.max_listed_files],
            "deleted_directories": deleted_dirs[: self.config.max_listed_files],
            "current_structure": current_structure,
            "previous_structure": previous_structure,
            "detailed_changes": detailed_changes,
            "summary": self._generate_change_summary(
                len(added_files),
                len(deleted_files),
                len(forbidden_files),
                len(added_dirs),
                len(deleted_dirs),
            ),
        }

    def _check_forbidden_files(self, files: Set[str]) -> List[str]:
        """
        检查禁止的文件模式

        Args:
            files: 文件路径集合

        Returns:
            匹配禁止模式的文件列表
        """
        forbidden = []

        for file_path in files:
            for pattern in self.config.forbidden_patterns:
                if fnmatch.fnmatch(file_path, pattern) or fnmatch.fnmatch(
                    file_path.lower(), pattern.lower()
                ):
                    forbidden.append(file_path)
                    break

        return forbidden

    def _determine_structure_status(
        self,
        added_files: List[str],
        deleted_files: List[str],
        forbidden_files: List[str],
    ) -> StatusType:
        """
        根据结构变化确定状态

        Args:
            added_files: 新增文件列表
            deleted_files: 删除文件列表
            forbidden_files: 禁止文件列表

        Returns:
            状态类型
        """
        # 如果有禁止文件，直接失败
        if forbidden_files:
            return "FAILED"

        # 如果有文件变化，警告
        if added_files or deleted_files:
            return "WARNING"

        return "PASSED"

    def _generate_detailed_changes(
        self,
        current_structure: DirectoryStructure,
        previous_structure: DirectoryStructure,
        added_files: List[str],
        deleted_files: List[str],
        added_dirs: List[str],
        deleted_dirs: List[str],
    ) -> Dict[str, Any]:
        """
        生成详细的变化信息

        Returns:
            详细变化信息字典
        """
        # 计算大小变化
        size_change = (
            current_structure.total_size_bytes - previous_structure.total_size_bytes
        )
        file_count_change = (
            current_structure.total_files - previous_structure.total_files
        )
        dir_count_change = (
            current_structure.total_directories - previous_structure.total_directories
        )

        # 获取新增文件的大小信息
        added_files_info = []
        for file_entry in current_structure.files:
            if file_entry.relative_path in added_files:
                added_files_info.append(
                    {
                        "path": file_entry.relative_path,
                        "size_bytes": file_entry.size_bytes,
                        "formatted_size": self._format_size(file_entry.size_bytes),
                    }
                )

        # 获取删除文件的大小信息
        deleted_files_info = []
        for file_entry in previous_structure.files:
            if file_entry.relative_path in deleted_files:
                deleted_files_info.append(
                    {
                        "path": file_entry.relative_path,
                        "size_bytes": file_entry.size_bytes,
                        "formatted_size": self._format_size(file_entry.size_bytes),
                    }
                )

        return {
            "total_size_change_bytes": size_change,
            "total_size_change_formatted": self._format_size(abs(size_change)),
            "file_count_change": file_count_change,
            "directory_count_change": dir_count_change,
            "added_files_info": added_files_info[: self.config.max_listed_files],
            "deleted_files_info": deleted_files_info[: self.config.max_listed_files],
            "added_directories_info": added_dirs[: self.config.max_listed_files],
            "deleted_directories_info": deleted_dirs[: self.config.max_listed_files],
        }

    def _generate_change_summary(
        self,
        added_count: int,
        deleted_count: int,
        forbidden_count: int,
        added_dir_count: int,
        deleted_dir_count: int,
    ) -> str:
        """
        生成变化摘要

        Returns:
            变化摘要字符串
        """
        changes = []

        if added_count > 0:
            changes.append(f"新增{added_count}个文件")
        if deleted_count > 0:
            changes.append(f"删除{deleted_count}个文件")
        if added_dir_count > 0:
            changes.append(f"新增{added_dir_count}个目录")
        if deleted_dir_count > 0:
            changes.append(f"删除{deleted_dir_count}个目录")
        if forbidden_count > 0:
            changes.append(f"发现{forbidden_count}个禁止文件")

        if not changes:
            return "目录结构无变化"

        return "，".join(changes)

    def _format_size(self, size_bytes: int) -> str:
        """
        格式化文件大小（复用SizeAnalyzer的方法）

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
