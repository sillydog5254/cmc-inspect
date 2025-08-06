"""FastMCP服务器主入口"""

import asyncio
import sys
from typing import Optional

from fastmcp import FastMCP

from .config import (
    DEFAULT_ANALYSIS_CONFIG,
    DEFAULT_MCP_CONFIG,
    AnalysisConfig,
    MCPServerConfig,
)
from .mcp_tools.analyze_package import setup_analyze_tools
from .mcp_tools.compare_packages import setup_compare_tools


def create_mcp_server(
    analysis_config: Optional[AnalysisConfig] = None,
    mcp_config: Optional[MCPServerConfig] = None,
) -> FastMCP:
    """
    创建MCP服务器实例

    Args:
        analysis_config: 分析配置
        mcp_config: MCP服务器配置

    Returns:
        配置好的MCP服务器实例
    """
    if analysis_config is None:
        analysis_config = DEFAULT_ANALYSIS_CONFIG

    if mcp_config is None:
        mcp_config = DEFAULT_MCP_CONFIG

    # 创建MCP服务器实例
    mcp = FastMCP(mcp_config.server_name)

    # 注册工具
    if mcp_config.enable_analyze_tool:
        setup_analyze_tools(mcp, analysis_config)

    if mcp_config.enable_compare_tool:
        setup_compare_tools(mcp, analysis_config)

    # 添加服务器信息工具
    @mcp.tool()
    async def get_server_info() -> dict:
        """
        获取服务器信息和配置

        Returns:
            服务器信息字典
        """
        return {
            "server_name": mcp_config.server_name,
            "server_version": mcp_config.server_version,
            "analysis_config": analysis_config.model_dump(),
            "mcp_config": mcp_config.model_dump(),
            "available_tools": [
                "analyze_package" if mcp_config.enable_analyze_tool else None,
                "extract_package" if mcp_config.enable_analyze_tool else None,
                "get_package_info" if mcp_config.enable_analyze_tool else None,
                "compare_packages" if mcp_config.enable_compare_tool else None,
                "compare_packages_detailed" if mcp_config.enable_compare_tool else None,
                "quick_size_compare" if mcp_config.enable_compare_tool else None,
                "get_server_info",
            ],
        }

    @mcp.tool()
    async def check_server_health() -> dict:
        """
        检查服务器健康状态

        Returns:
            健康状态信息
        """
        import os
        import platform

        import psutil

        try:
            # 获取系统信息
            system_info = {
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "memory_usage_mb": round(
                    psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024, 2
                ),
                "cpu_count": psutil.cpu_count(),
                "disk_usage": {},
            }

            # 检查临时目录
            temp_dir = analysis_config.temp_dir
            if os.path.exists(temp_dir):
                disk_usage = psutil.disk_usage(temp_dir)
                system_info["disk_usage"] = {
                    "temp_dir": temp_dir,
                    "total_gb": round(disk_usage.total / (1024**3), 2),
                    "free_gb": round(disk_usage.free / (1024**3), 2),
                    "used_gb": round(disk_usage.used / (1024**3), 2),
                }

            return {
                "status": "healthy",
                "timestamp": str(analysis_config.temp_dir),
                "system_info": system_info,
                "config_status": {
                    "temp_dir_exists": os.path.exists(temp_dir),
                    "temp_dir_writable": os.access(temp_dir, os.W_OK)
                    if os.path.exists(temp_dir)
                    else False,
                },
            }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "error_type": type(e).__name__,
            }

    return mcp


async def run_server(
    analysis_config: Optional[AnalysisConfig] = None,
    mcp_config: Optional[MCPServerConfig] = None,
):
    """
    运行MCP服务器

    Args:
        analysis_config: 分析配置
        mcp_config: MCP服务器配置
    """
    # 创建服务器
    mcp = create_mcp_server(analysis_config, mcp_config)

    # 打印启动信息
    config = mcp_config or DEFAULT_MCP_CONFIG
    print(f"启动 {config.server_name} v{config.server_version}")
    print(
        f"分析配置: 大小阈值={analysis_config.size_threshold_percentage}%, 临时目录={analysis_config.temp_dir}"
    )
    print("可用工具:")
    if config.enable_analyze_tool:
        print("  - analyze_package: 分析单个软件包")
        print("  - extract_package: 解压软件包")
        print("  - get_package_info: 获取软件包信息")
    if config.enable_compare_tool:
        print("  - compare_packages: 比较两个软件包版本")
        print("  - compare_packages_detailed: 详细比较分析")
        print("  - quick_size_compare: 快速大小比较")
    print("  - get_server_info: 获取服务器信息")
    print("  - check_server_health: 检查服务器健康状态")
    print()

    try:
        # 运行服务器
        await mcp.run()
    except KeyboardInterrupt:
        print("\n收到中断信号，正在关闭服务器...")
    except Exception as e:
        print(f"服务器运行错误: {e}")
        sys.exit(1)


async def main():
    """主入口函数"""
    import argparse
    import json
    from pathlib import Path

    parser = argparse.ArgumentParser(description="CMC软件包分析MCP服务器")
    parser.add_argument("--config", type=str, help="配置文件路径（JSON格式）")
    parser.add_argument("--temp-dir", type=str, help="临时目录路径")
    parser.add_argument("--size-threshold", type=float, help="大小变化阈值百分比")
    parser.add_argument("--verbose", action="store_true", help="详细输出模式")

    args = parser.parse_args()

    # 加载配置
    analysis_config = DEFAULT_ANALYSIS_CONFIG
    mcp_config = DEFAULT_MCP_CONFIG

    if args.config:
        config_path = Path(args.config)
        if config_path.exists():
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    config_data = json.load(f)

                if "analysis" in config_data:
                    analysis_config = AnalysisConfig(**config_data["analysis"])
                if "mcp" in config_data:
                    mcp_config = MCPServerConfig(**config_data["mcp"])

                print(f"已加载配置文件: {config_path}")
            except Exception as e:
                print(f"加载配置文件失败: {e}")
                sys.exit(1)
        else:
            print(f"配置文件不存在: {config_path}")
            sys.exit(1)

    # 应用命令行参数覆盖
    if args.temp_dir:
        analysis_config.temp_dir = args.temp_dir
    if args.size_threshold:
        analysis_config.size_threshold_percentage = args.size_threshold
    if args.verbose:
        analysis_config.verbose = True

    # 确保临时目录存在
    temp_path = Path(analysis_config.temp_dir)
    temp_path.mkdir(parents=True, exist_ok=True)

    # 运行服务器
    await run_server(analysis_config, mcp_config)


if __name__ == "__main__":
    asyncio.run(main())
