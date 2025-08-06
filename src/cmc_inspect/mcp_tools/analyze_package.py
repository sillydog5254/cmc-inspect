"""MCP工具：软件包分析"""

from pathlib import Path
from typing import Any, Dict

from fastmcp import FastMCP

from ..analyzers.size import SizeAnalyzer
from ..analyzers.structure import StructureAnalyzer
from ..config import AnalysisConfig
from ..models.package_info import PackageInfo
from ..tools.package_extractor import PackageExtractor


def setup_analyze_tools(mcp: FastMCP, config: AnalysisConfig = None):
    """设置软件包分析工具"""

    if config is None:
        from ..config import DEFAULT_ANALYSIS_CONFIG

        config = DEFAULT_ANALYSIS_CONFIG

    @mcp.tool()
    async def analyze_package(
        package_path: str,
        package_name: str = None,
        package_version: str = "unknown",
        temp_dir: str = None,
    ) -> Dict[str, Any]:
        """
        分析软件包的目录结构和大小

        Args:
            package_path: 软件包文件路径
            package_name: 软件包名称（可选，默认从文件名推断）
            package_version: 版本号（可选）
            temp_dir: 临时解压目录（可选，默认使用配置中的目录）

        Returns:
            包含目录结构和大小信息的分析结果
        """
        try:
            # 验证软件包路径
            package_file = Path(package_path)
            if not package_file.exists():
                return {"success": False, "error": f"软件包文件不存在: {package_path}"}

            # 确定软件包名称
            if package_name is None:
                package_name = package_file.stem

            # 确定临时目录
            if temp_dir is None:
                temp_dir = config.temp_dir

            # 创建软件包信息
            package_info = PackageInfo(
                name=package_name,
                version=package_version,
                file_path=package_file,
                size_bytes=package_file.stat().st_size,
            )

            # 解压软件包
            extractor = PackageExtractor()
            extracted_path = await extractor.extract(
                package_path, f"{temp_dir}/{package_name}"
            )
            package_info.extracted_path = Path(extracted_path)

            # 执行分析
            structure_analyzer = StructureAnalyzer(config)
            size_analyzer = SizeAnalyzer(config)

            structure_result = await structure_analyzer.analyze(package_info)
            size_result = await size_analyzer.analyze(package_info)

            return {
                "success": True,
                "package_info": {
                    "name": package_info.name,
                    "version": package_info.version,
                    "file_path": str(package_info.file_path),
                    "size_bytes": package_info.size_bytes,
                    "extracted_path": str(package_info.extracted_path),
                    "formatted_size": size_result["formatted_size"],
                },
                "structure_analysis": {
                    "total_files": structure_result.total_files,
                    "total_directories": structure_result.total_directories,
                    "total_size_bytes": structure_result.total_size_bytes,
                    "summary": structure_result.get_summary(),
                    "directories": structure_result.directories[
                        : config.max_listed_files
                    ],
                    "sample_files": [
                        {
                            "path": f.relative_path,
                            "size": f.size_bytes,
                            "formatted_size": size_analyzer._format_size(f.size_bytes),
                        }
                        for f in structure_result.files[: config.max_listed_files]
                    ],
                },
                "size_analysis": size_result,
                "metadata": {
                    "analysis_config": config.model_dump(),
                    "supported_formats": PackageExtractor.get_supported_formats(),
                },
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"分析软件包时出错: {str(e)}",
                "error_type": type(e).__name__,
            }

    @mcp.tool()
    async def extract_package(
        package_path: str, extract_dir: str = None
    ) -> Dict[str, Any]:
        """
        解压软件包到指定目录

        Args:
            package_path: 软件包文件路径
            extract_dir: 解压目标目录（可选）

        Returns:
            解压结果信息
        """
        try:
            # 验证软件包路径
            package_file = Path(package_path)
            if not package_file.exists():
                return {"success": False, "error": f"软件包文件不存在: {package_path}"}

            # 检查是否支持该格式
            if not PackageExtractor.is_supported_format(package_path):
                return {
                    "success": False,
                    "error": f"不支持的文件格式: {package_file.suffix}",
                    "supported_formats": PackageExtractor.get_supported_formats(),
                }

            # 解压软件包
            extractor = PackageExtractor()
            extracted_path = await extractor.extract(package_path, extract_dir)

            # 获取解压后的基本信息
            from ..tools.file_utils import calculate_directory_size, get_file_count

            file_count, dir_count = get_file_count(extracted_path)
            total_size = calculate_directory_size(extracted_path)

            return {
                "success": True,
                "package_path": package_path,
                "extracted_path": extracted_path,
                "extraction_info": {
                    "total_files": file_count,
                    "total_directories": dir_count,
                    "total_size_bytes": total_size,
                    "formatted_size": SizeAnalyzer(config)._format_size(total_size),
                },
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"解压软件包时出错: {str(e)}",
                "error_type": type(e).__name__,
            }

    @mcp.tool()
    async def get_package_info(package_path: str) -> Dict[str, Any]:
        """
        获取软件包基本信息（不解压）

        Args:
            package_path: 软件包文件路径

        Returns:
            软件包基本信息
        """
        try:
            # 验证软件包路径
            package_file = Path(package_path)
            if not package_file.exists():
                return {"success": False, "error": f"软件包文件不存在: {package_path}"}

            # 获取文件统计信息
            stat = package_file.stat()

            # 检查格式支持
            is_supported = PackageExtractor.is_supported_format(package_path)

            size_analyzer = SizeAnalyzer(config)

            return {
                "success": True,
                "package_info": {
                    "name": package_file.stem,
                    "file_path": str(package_file),
                    "file_name": package_file.name,
                    "file_extension": package_file.suffix,
                    "size_bytes": stat.st_size,
                    "formatted_size": size_analyzer._format_size(stat.st_size),
                    "is_supported_format": is_supported,
                    "created_time": stat.st_ctime,
                    "modified_time": stat.st_mtime,
                },
                "format_info": {
                    "is_supported": is_supported,
                    "supported_formats": PackageExtractor.get_supported_formats(),
                },
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"获取软件包信息时出错: {str(e)}",
                "error_type": type(e).__name__,
            }
