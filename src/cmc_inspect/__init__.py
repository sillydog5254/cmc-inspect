"""
CMC Package Inspector - 用于CI/CD质量门禁的自动化软件包分析代理

这是一个基于FastMCP的MCP服务器，为AI代理提供软件包分析工具，
专门用于在CI/CD流水线中对软件包进行质量检查和版本比较。

主要功能：
- 软件包大小分析和变化检测
- 目录结构分析和文件变化跟踪
- 禁止文件模式检查
- 完整的版本比较报告（JSON格式输出）

使用方式：
1. 作为MCP服务器: cmc-inspect-server
2. 作为CLI工具: cmc-inspect compare package1.zip package2.zip
"""

__version__ = "0.1.0"
__author__ = "SillyDog5254"
__email__ = "ruyileng26@gmail.com"

# 导出核心组件
from .analyzers import BaseAnalyzer, SizeAnalyzer, StructureAnalyzer
from .config import (
    DEFAULT_ANALYSIS_CONFIG,
    DEFAULT_MCP_CONFIG,
    AnalysisConfig,
    MCPServerConfig,
)
from .models import (
    AnalysisInfo,
    AnalysisResult,
    PackageInfo,
    SizeCheckResult,
    StatusType,
    StructureCheckResult,
)
from .server import create_mcp_server, run_server
from .tools import PackageExtractor, calculate_directory_size, format_size

__all__ = [
    # 版本信息
    "__version__",
    "__author__",
    "__email__",
    # 核心模型
    "PackageInfo",
    "AnalysisResult",
    "AnalysisInfo",
    "SizeCheckResult",
    "StructureCheckResult",
    "StatusType",
    # 分析器
    "BaseAnalyzer",
    "StructureAnalyzer",
    "SizeAnalyzer",
    # 工具
    "PackageExtractor",
    "calculate_directory_size",
    "format_size",
    # 配置
    "AnalysisConfig",
    "MCPServerConfig",
    "DEFAULT_ANALYSIS_CONFIG",
    "DEFAULT_MCP_CONFIG",
    # 服务器
    "create_mcp_server",
    "run_server",
]


def main() -> None:
    """向后兼容的主入口函数"""
    import sys

    print("请使用 'cmc-inspect-server' 启动MCP服务器")
    print("或使用 'cmc-inspect' 使用CLI工具")
    sys.exit(1)
