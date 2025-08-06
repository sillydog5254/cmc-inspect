"""MCP工具：软件包比较"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from fastmcp import FastMCP

from ..analyzers.size import SizeAnalyzer
from ..analyzers.structure import StructureAnalyzer
from ..config import AnalysisConfig
from ..models.analysis_result import (
    AnalysisInfo,
    AnalysisResult,
    SizeCheckResult,
    StructureCheckResult,
)
from ..models.package_info import PackageInfo
from ..tools.package_extractor import PackageExtractor


def setup_compare_tools(mcp: FastMCP, config: AnalysisConfig = None):
    """设置软件包比较工具"""

    if config is None:
        from ..config import DEFAULT_ANALYSIS_CONFIG

        config = DEFAULT_ANALYSIS_CONFIG

    @mcp.tool()
    async def compare_packages(
        current_package_path: str,
        previous_package_path: str,
        current_version: str = "unknown",
        previous_version: str = "unknown",
        temp_dir: str = None,
    ) -> Dict[str, Any]:
        """
        比较两个软件包版本的差异 - 主要工具，输出README.md定义的JSON格式

        Args:
            current_package_path: 当前版本软件包路径
            previous_package_path: 前一版本软件包路径
            current_version: 当前版本号
            previous_version: 前一版本号
            temp_dir: 临时解压目录（可选）

        Returns:
            完整的比较分析结果（符合README.md规范的JSON格式）
        """
        try:
            # 验证文件存在
            current_file = Path(current_package_path)
            previous_file = Path(previous_package_path)

            if not current_file.exists():
                return AnalysisResult.create_failed_result(
                    f"当前软件包文件不存在: {current_package_path}", current_version
                ).model_dump()

            if not previous_file.exists():
                return AnalysisResult.create_failed_result(
                    f"前一版本软件包文件不存在: {previous_package_path}",
                    current_version,
                ).model_dump()

            # 确定临时目录
            if temp_dir is None:
                temp_dir = config.temp_dir

            # 创建PackageInfo对象
            current_info = PackageInfo(
                name=current_file.stem,
                version=current_version,
                file_path=current_file,
                size_bytes=current_file.stat().st_size,
            )

            previous_info = PackageInfo(
                name=previous_file.stem,
                version=previous_version,
                file_path=previous_file,
                size_bytes=previous_file.stat().st_size,
            )

            # 解压软件包
            extractor = PackageExtractor()
            current_extracted = await extractor.extract(
                current_package_path, f"{temp_dir}/current_{current_version}"
            )
            previous_extracted = await extractor.extract(
                previous_package_path, f"{temp_dir}/previous_{previous_version}"
            )

            current_info.extracted_path = Path(current_extracted)
            previous_info.extracted_path = Path(previous_extracted)

            # 执行比较分析
            structure_analyzer = StructureAnalyzer(config)
            size_analyzer = SizeAnalyzer(config)

            structure_comparison = await structure_analyzer.compare(
                current_info, previous_info
            )
            size_comparison = await size_analyzer.compare(current_info, previous_info)

            # 构建分析信息
            analysis_info = AnalysisInfo(
                current_version=current_version,
                previous_version=previous_version,
                timestamp_utc=datetime.utcnow(),
            )

            # 构建大小检查结果
            size_check = SizeCheckResult(
                status=size_comparison["status"],
                current_size_bytes=size_comparison["current_size_bytes"],
                previous_size_bytes=size_comparison["previous_size_bytes"],
                change_percentage=size_comparison["change_percentage"],
                threshold_percentage=size_comparison["threshold_percentage"],
            )

            # 构建结构检查结果
            structure_check = StructureCheckResult(
                status=structure_comparison["status"],
                added_files=structure_comparison["added_files"],
                deleted_files=structure_comparison["deleted_files"],
                forbidden_files=structure_comparison["forbidden_files"],
            )

            # 创建分析结果对象
            result = AnalysisResult(
                analysis_info=analysis_info,
                overall_status="PASSED",  # 临时值，会被重新计算
                size_check=size_check,
                structure_check=structure_check,
                summary="",  # 临时值，会被重新生成
            )

            # 重新计算总体状态和摘要
            result.overall_status = result.determine_overall_status()
            result.summary = result.generate_summary()

            # 返回符合README.md规范的JSON格式
            return result.model_dump()

        except Exception as e:
            return AnalysisResult.create_failed_result(
                f"比较软件包时出错: {str(e)}", current_version
            ).model_dump()

    @mcp.tool()
    async def compare_packages_detailed(
        current_package_path: str,
        previous_package_path: str,
        current_version: str = "unknown",
        previous_version: str = "unknown",
        temp_dir: str = None,
    ) -> Dict[str, Any]:
        """
        比较两个软件包版本的详细差异（包含更多分析细节）

        Args:
            current_package_path: 当前版本软件包路径
            previous_package_path: 前一版本软件包路径
            current_version: 当前版本号
            previous_version: 前一版本号
            temp_dir: 临时解压目录（可选）

        Returns:
            详细的比较分析结果，包含更多调试和分析信息
        """
        try:
            # 首先调用标准比较
            standard_result = await compare_packages(
                current_package_path,
                previous_package_path,
                current_version,
                previous_version,
                temp_dir,
            )

            # 如果标准比较失败，直接返回
            if (
                "error" in standard_result
                or standard_result.get("overall_status") == "FAILED"
            ):
                return standard_result

            # 进行详细分析
            current_file = Path(current_package_path)
            previous_file = Path(previous_package_path)

            if temp_dir is None:
                temp_dir = config.temp_dir

            # 重新创建PackageInfo对象（为了获取详细信息）
            current_info = PackageInfo(
                name=current_file.stem,
                version=current_version,
                file_path=current_file,
                size_bytes=current_file.stat().st_size,
                extracted_path=Path(f"{temp_dir}/current_{current_version}"),
            )

            previous_info = PackageInfo(
                name=previous_file.stem,
                version=previous_version,
                file_path=previous_file,
                size_bytes=previous_file.stat().st_size,
                extracted_path=Path(f"{temp_dir}/previous_{previous_version}"),
            )

            # 获取详细的结构信息
            structure_analyzer = StructureAnalyzer(config)
            structure_comparison = await structure_analyzer.compare(
                current_info, previous_info
            )

            # 添加详细信息到标准结果
            detailed_result = standard_result.copy()
            detailed_result["detailed_analysis"] = {
                "structure_details": structure_comparison.get("detailed_changes", {}),
                "current_structure_summary": structure_comparison[
                    "current_structure"
                ].get_summary(),
                "previous_structure_summary": structure_comparison[
                    "previous_structure"
                ].get_summary(),
                "change_summary": structure_comparison.get("summary", ""),
                "analysis_metadata": {
                    "config_used": config.model_dump(),
                    "temp_directories": {
                        "current": str(current_info.extracted_path),
                        "previous": str(previous_info.extracted_path),
                    },
                },
            }

            return detailed_result

        except Exception as e:
            return {
                "success": False,
                "error": f"详细比较分析时出错: {str(e)}",
                "error_type": type(e).__name__,
            }

    @mcp.tool()
    async def quick_size_compare(
        current_package_path: str, previous_package_path: str
    ) -> Dict[str, Any]:
        """
        快速比较两个软件包的大小（不解压）

        Args:
            current_package_path: 当前版本软件包路径
            previous_package_path: 前一版本软件包路径

        Returns:
            大小比较结果
        """
        try:
            # 验证文件存在
            current_file = Path(current_package_path)
            previous_file = Path(previous_package_path)

            if not current_file.exists():
                return {
                    "success": False,
                    "error": f"当前软件包文件不存在: {current_package_path}",
                }

            if not previous_file.exists():
                return {
                    "success": False,
                    "error": f"前一版本软件包文件不存在: {previous_package_path}",
                }

            # 获取文件大小
            current_size = current_file.stat().st_size
            previous_size = previous_file.stat().st_size

            # 计算变化
            if previous_size == 0:
                change_percentage = 100.0 if current_size > 0 else 0.0
            else:
                change_percentage = (
                    (current_size - previous_size) / previous_size
                ) * 100

            size_change_bytes = current_size - previous_size

            # 使用大小分析器格式化
            size_analyzer = SizeAnalyzer(config)
            status = size_analyzer._determine_size_status(change_percentage)

            return {
                "success": True,
                "size_comparison": {
                    "status": status,
                    "current_size_bytes": current_size,
                    "previous_size_bytes": previous_size,
                    "change_percentage": round(change_percentage, 2),
                    "size_change_bytes": size_change_bytes,
                    "current_formatted_size": size_analyzer._format_size(current_size),
                    "previous_formatted_size": size_analyzer._format_size(
                        previous_size
                    ),
                    "change_description": size_analyzer._get_change_description(
                        change_percentage, size_change_bytes
                    ),
                    "threshold_percentage": config.size_threshold_percentage,
                },
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"快速大小比较时出错: {str(e)}",
                "error_type": type(e).__name__,
            }
