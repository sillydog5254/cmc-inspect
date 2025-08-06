#!/usr/bin/env python3
"""CMC软件包分析工具演示脚本

这个脚本演示了CMC软件包分析工具的主要功能：
1. 分析单个软件包
2. 比较两个软件包版本
3. 生成符合README.md规范的JSON报告
"""

import asyncio
import json
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from fastmcp import FastMCP

from cmc_inspect.config import DEFAULT_ANALYSIS_CONFIG
from cmc_inspect.mcp_tools.analyze_package import setup_analyze_tools
from cmc_inspect.mcp_tools.compare_packages import setup_compare_tools


async def demo_analysis():
    """演示分析功能"""
    print("=" * 60)
    print("CMC软件包分析工具演示")
    print("=" * 60)

    # 创建MCP实例用于工具调用
    mcp = FastMCP("Demo MCP")
    setup_analyze_tools(mcp, DEFAULT_ANALYSIS_CONFIG)
    setup_compare_tools(mcp, DEFAULT_ANALYSIS_CONFIG)

    # 获取工具函数
    tools = {}
    for tool_name, tool_info in mcp.list_tools().items():
        tools[tool_name] = tool_info["handler"]

    sample_dir = project_root / "examples" / "sample_packages"

    print("\n1. 分析单个软件包")
    print("-" * 30)

    # 分析v1.0
    v1_path = str(sample_dir / "example-package-v1.0.zip")
    result = await tools["analyze_package"](
        package_path=v1_path, package_version="B-102"
    )

    if result["success"]:
        print(
            f"✓ 成功分析 {result['package_info']['name']} v{result['package_info']['version']}"
        )
        print(f"  文件大小: {result['package_info']['formatted_size']}")
        print(f"  包含 {result['structure_analysis']['total_files']} 个文件")
        print(f"  解压后大小: {result['structure_analysis']['total_size_bytes']} bytes")
    else:
        print(f"✗ 分析失败: {result['error']}")

    print("\n2. 比较软件包版本（正常变更）")
    print("-" * 30)

    # 比较v1.0和v2.0
    v2_path = str(sample_dir / "example-package-v2.0.zip")
    comparison = await tools["compare_packages"](
        current_package_path=v2_path,
        previous_package_path=v1_path,
        current_version="B-103",
        previous_version="B-102",
    )

    print("完整JSON报告（符合README.md规范）:")
    print(json.dumps(comparison, ensure_ascii=False, indent=2))

    print(f"\n状态: {comparison['overall_status']}")
    print(f"摘要: {comparison['summary']}")

    print("\n3. 比较软件包版本（包含禁止文件）")
    print("-" * 30)

    # 比较v2.0和v2.1（包含禁止文件）
    v2_1_path = str(sample_dir / "example-package-v2.1.zip")
    forbidden_comparison = await tools["compare_packages"](
        current_package_path=v2_1_path,
        previous_package_path=v2_path,
        current_version="B-104",
        previous_version="B-103",
    )

    print("发现禁止文件的报告:")
    print(json.dumps(forbidden_comparison, ensure_ascii=False, indent=2))

    print(f"\n状态: {forbidden_comparison['overall_status']}")
    print(f"摘要: {forbidden_comparison['summary']}")
    print(f"禁止文件: {forbidden_comparison['structure_check']['forbidden_files']}")

    print("\n4. 快速大小比较")
    print("-" * 30)

    quick_result = await tools["quick_size_compare"](
        current_package_path=v2_1_path, previous_package_path=v1_path
    )

    if quick_result["success"]:
        size_info = quick_result["size_comparison"]
        print("✓ 快速大小比较完成")
        print(f"  状态: {size_info['status']}")
        print(f"  大小变化: {size_info['change_description']}")
        print(f"  当前大小: {size_info['current_formatted_size']}")
        print(f"  前一大小: {size_info['previous_formatted_size']}")
    else:
        print(f"✗ 快速比较失败: {quick_result['error']}")

    print("\n" + "=" * 60)
    print("演示完成！")
    print("=" * 60)


def main():
    """主函数"""
    print("正在启动CMC软件包分析工具演示...")

    # 检查示例软件包是否存在
    sample_dir = project_root / "examples" / "sample_packages"
    required_files = [
        "example-package-v1.0.zip",
        "example-package-v2.0.zip",
        "example-package-v2.1.zip",
    ]

    for file_name in required_files:
        file_path = sample_dir / file_name
        if not file_path.exists():
            print(f"错误: 示例文件不存在: {file_path}")
            print(
                "请运行 'python examples/sample_packages/create_samples.py' 创建示例文件"
            )
            return 1

    # 运行演示
    try:
        asyncio.run(demo_analysis())
        return 0
    except Exception as e:
        print(f"演示过程中发生错误: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
