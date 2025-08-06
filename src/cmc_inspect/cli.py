"""命令行界面模块"""

import argparse
import asyncio
import sys
from pathlib import Path

from .analyzers.size import SizeAnalyzer
from .analyzers.structure import StructureAnalyzer
from .config import AnalysisConfig, load_config
from .models.analysis_result import AnalysisResult
from .models.package_info import PackageInfo
from .tools.package_extractor import PackageExtractor


async def analyze_package_cli(args) -> int:
    """分析单个软件包的CLI处理函数"""
    try:
        # 加载配置
        config = load_config()
        if args.config:
            config_path = Path(args.config)
            if config_path.exists():
                import json

                with open(config_path, "r", encoding="utf-8") as f:
                    config_data = json.load(f)
                config = AnalysisConfig(**config_data.get("analysis", {}))

        # 应用命令行参数
        if args.temp_dir:
            config.temp_dir = args.temp_dir
        if args.size_threshold:
            config.size_threshold_percentage = args.size_threshold

        # 验证软件包路径
        package_file = Path(args.package_path)
        if not package_file.exists():
            print(f"错误：软件包文件不存在: {args.package_path}")
            return 1

        # 创建软件包信息
        package_info = PackageInfo(
            name=args.package_name or package_file.stem,
            version=args.version,
            file_path=package_file,
            size_bytes=package_file.stat().st_size,
        )

        if args.verbose:
            print(f"正在分析软件包: {package_info.name} v{package_info.version}")
            print(f"文件路径: {package_info.file_path}")
            print(f"文件大小: {package_info.size_bytes} bytes")

        # 解压软件包
        extractor = PackageExtractor()
        extracted_path = await extractor.extract(
            str(package_info.file_path), f"{config.temp_dir}/{package_info.name}"
        )
        package_info.extracted_path = Path(extracted_path)

        if args.verbose:
            print(f"已解压到: {extracted_path}")

        # 执行分析
        structure_analyzer = StructureAnalyzer(config)
        size_analyzer = SizeAnalyzer(config)

        structure_result = await structure_analyzer.analyze(package_info)
        size_result = await size_analyzer.analyze(package_info)

        # 输出结果
        if args.output_format == "json":
            result = {
                "package_info": {
                    "name": package_info.name,
                    "version": package_info.version,
                    "file_path": str(package_info.file_path),
                    "size_bytes": package_info.size_bytes,
                },
                "structure_analysis": {
                    "total_files": structure_result.total_files,
                    "total_directories": structure_result.total_directories,
                    "total_size_bytes": structure_result.total_size_bytes,
                },
                "size_analysis": size_result,
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"\n分析结果 - {package_info.name} v{package_info.version}")
            print("=" * 50)
            print(f"软件包大小: {size_result['formatted_size']}")
            print(f"文件总数: {structure_result.total_files}")
            print(f"目录总数: {structure_result.total_directories}")
            print(
                f"内容总大小: {structure_analyzer._format_size(structure_result.total_size_bytes)}"
            )

        # 清理临时文件
        if config.cleanup_temp_files:
            PackageExtractor.cleanup_directory(extracted_path)

        return 0

    except Exception as e:
        print(f"分析失败: {str(e)}")
        return 1


async def compare_packages_cli(args) -> int:
    """比较两个软件包的CLI处理函数"""
    try:
        # 加载配置
        config = load_config()
        if args.config:
            config_path = Path(args.config)
            if config_path.exists():
                import json

                with open(config_path, "r", encoding="utf-8") as f:
                    config_data = json.load(f)
                config = AnalysisConfig(**config_data.get("analysis", {}))

        # 应用命令行参数
        if args.temp_dir:
            config.temp_dir = args.temp_dir
        if args.size_threshold:
            config.size_threshold_percentage = args.size_threshold

        # 验证软件包路径
        current_file = Path(args.current_package)
        previous_file = Path(args.previous_package)

        if not current_file.exists():
            print(f"错误：当前软件包文件不存在: {args.current_package}")
            return 1

        if not previous_file.exists():
            print(f"错误：前一版本软件包文件不存在: {args.previous_package}")
            return 1

        # 创建软件包信息
        current_info = PackageInfo(
            name=current_file.stem,
            version=args.current_version,
            file_path=current_file,
            size_bytes=current_file.stat().st_size,
        )

        previous_info = PackageInfo(
            name=previous_file.stem,
            version=args.previous_version,
            file_path=previous_file,
            size_bytes=previous_file.stat().st_size,
        )

        if args.verbose:
            print("正在比较软件包:")
            print(
                f"  当前版本: {current_info.name} v{current_info.version} ({current_info.size_bytes} bytes)"
            )
            print(
                f"  前一版本: {previous_info.name} v{previous_info.version} ({previous_info.size_bytes} bytes)"
            )

        # 解压软件包
        extractor = PackageExtractor()
        current_extracted = await extractor.extract(
            str(current_info.file_path),
            f"{config.temp_dir}/current_{current_info.version}",
        )
        previous_extracted = await extractor.extract(
            str(previous_info.file_path),
            f"{config.temp_dir}/previous_{previous_info.version}",
        )

        current_info.extracted_path = Path(current_extracted)
        previous_info.extracted_path = Path(previous_extracted)

        if args.verbose:
            print(f"已解压当前版本到: {current_extracted}")
            print(f"已解压前一版本到: {previous_extracted}")

        # 执行比较分析
        structure_analyzer = StructureAnalyzer(config)
        size_analyzer = SizeAnalyzer(config)

        structure_comparison = await structure_analyzer.compare(
            current_info, previous_info
        )
        size_comparison = await size_analyzer.compare(current_info, previous_info)

        # 构建完整的分析结果（符合README.md格式）
        from datetime import datetime

        from .models.analysis_result import (
            AnalysisInfo,
            SizeCheckResult,
            StructureCheckResult,
        )

        analysis_info = AnalysisInfo(
            current_version=current_info.version,
            previous_version=previous_info.version,
            timestamp_utc=datetime.utcnow(),
        )

        size_check = SizeCheckResult(
            status=size_comparison["status"],
            current_size_bytes=size_comparison["current_size_bytes"],
            previous_size_bytes=size_comparison["previous_size_bytes"],
            change_percentage=size_comparison["change_percentage"],
            threshold_percentage=size_comparison["threshold_percentage"],
        )

        structure_check = StructureCheckResult(
            status=structure_comparison["status"],
            added_files=structure_comparison["added_files"],
            deleted_files=structure_comparison["deleted_files"],
            forbidden_files=structure_comparison["forbidden_files"],
        )

        result = AnalysisResult(
            analysis_info=analysis_info,
            overall_status="PASSED",  # 临时值
            size_check=size_check,
            structure_check=structure_check,
            summary="",  # 临时值
        )

        # 重新计算状态和摘要
        result.overall_status = result.determine_overall_status()
        result.summary = result.generate_summary()

        # 输出结果
        if args.output_format == "json":
            print(result.to_json_output())
        else:
            print(f"\n比较结果 - {current_info.version} vs {previous_info.version}")
            print("=" * 60)
            print(f"总体状态: {result.overall_status}")
            print(f"摘要: {result.summary}")
            print()
            print(f"大小检查: {size_check.status}")
            if size_check.change_percentage is not None:
                print(
                    f"  大小变化: {size_check.change_percentage:+.1f}% (阈值: ±{size_check.threshold_percentage}%)"
                )
                print(
                    f"  当前大小: {size_analyzer._format_size(size_check.current_size_bytes)}"
                )
                print(
                    f"  前一大小: {size_analyzer._format_size(size_check.previous_size_bytes)}"
                )
            print()
            print(f"结构检查: {structure_check.status}")
            if structure_check.added_files:
                print(
                    f"  新增文件 ({len(structure_check.added_files)}): {', '.join(structure_check.added_files[:5])}"
                )
            if structure_check.deleted_files:
                print(
                    f"  删除文件 ({len(structure_check.deleted_files)}): {', '.join(structure_check.deleted_files[:5])}"
                )
            if structure_check.forbidden_files:
                print(
                    f"  禁止文件 ({len(structure_check.forbidden_files)}): {', '.join(structure_check.forbidden_files[:5])}"
                )

        # 清理临时文件
        if config.cleanup_temp_files:
            PackageExtractor.cleanup_directory(current_extracted)
            PackageExtractor.cleanup_directory(previous_extracted)

        # 根据结果确定退出码
        return 0 if result.overall_status == "PASSED" else 1

    except Exception as e:
        print(f"比较失败: {str(e)}")
        return 1


async def server_cli(args) -> int:
    """启动MCP服务器的CLI处理函数"""
    from .server import main as server_main

    try:
        await server_main()
        return 0
    except Exception as e:
        print(f"服务器启动失败: {str(e)}")
        return 1


async def main():
    """主CLI入口函数"""
    parser = argparse.ArgumentParser(
        description="CMC软件包分析工具",
        epilog="例子:\n"
        "  %(prog)s analyze package.zip\n"
        "  %(prog)s compare current.zip previous.zip --current-version B-103 --previous-version B-102\n"
        "  %(prog)s server\n",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # 全局参数
    parser.add_argument("--config", help="配置文件路径（JSON格式）")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细输出")
    parser.add_argument(
        "--output-format", choices=["text", "json"], default="text", help="输出格式"
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # 分析命令
    analyze_parser = subparsers.add_parser("analyze", help="分析单个软件包")
    analyze_parser.add_argument("package_path", help="软件包文件路径")
    analyze_parser.add_argument("--package-name", help="软件包名称（默认从文件名推断）")
    analyze_parser.add_argument("--version", default="unknown", help="版本号")
    analyze_parser.add_argument("--temp-dir", help="临时解压目录")
    analyze_parser.add_argument(
        "--size-threshold", type=float, help="大小变化阈值百分比"
    )

    # 比较命令
    compare_parser = subparsers.add_parser("compare", help="比较两个软件包版本")
    compare_parser.add_argument("current_package", help="当前版本软件包路径")
    compare_parser.add_argument("previous_package", help="前一版本软件包路径")
    compare_parser.add_argument(
        "--current-version", default="unknown", help="当前版本号"
    )
    compare_parser.add_argument(
        "--previous-version", default="unknown", help="前一版本号"
    )
    compare_parser.add_argument("--temp-dir", help="临时解压目录")
    compare_parser.add_argument(
        "--size-threshold", type=float, help="大小变化阈值百分比"
    )

    # 服务器命令
    server_parser = subparsers.add_parser("server", help="启动MCP服务器")

    args = parser.parse_args()

    if args.command == "analyze":
        return await analyze_package_cli(args)
    elif args.command == "compare":
        return await compare_packages_cli(args)
    elif args.command == "server":
        return await server_cli(args)
    else:
        parser.print_help()
        return 1


def cli_main():
    """同步CLI入口点（用于setup.py脚本）"""
    return asyncio.run(main())


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
