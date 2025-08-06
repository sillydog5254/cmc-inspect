"""配置管理模块

本模块定义了CMC软件包分析工具的所有配置选项和配置管理功能。
使用Pydantic进行配置验证，确保配置的类型安全和数据有效性。

主要配置类:
    - AnalysisConfig: 分析相关的配置参数
    - MCPServerConfig: MCP服务器相关的配置参数

配置来源:
    - 默认值：代码中定义的合理默认值
    - JSON文件：通过配置文件加载自定义设置
    - 环境变量：支持通过环境变量覆盖配置
    - 命令行参数：CLI工具支持参数覆盖

配置示例:
    {
      "analysis": {
        "size_threshold_percentage": 15.0,
        "forbidden_patterns": ["*.log", "*.tmp"],
        "temp_dir": "./temp",
        "verbose": true
      },
      "mcp": {
        "server_name": "自定义分析代理",
        "enable_analyze_tool": true
      }
    }
"""

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class AnalysisConfig(BaseModel):
    """软件包分析配置模型

    包含所有与软件包分析相关的配置参数。这些参数控制分析行为、
    阈值设置、文件处理规则等。配置支持通过文件、环境变量等方式自定义。

    配置分类:
        1. 大小分析配置：控制大小变化的阈值判断
        2. 结构分析配置：控制目录结构检查规则
        3. 解压配置：控制文件解压和临时文件处理
        4. 输出配置：控制输出格式和详细程度

    使用示例:
        >>> # 使用默认配置
        >>> config = AnalysisConfig()
        >>>
        >>> # 自定义配置
        >>> config = AnalysisConfig(
        ...     size_threshold_percentage=20.0,
        ...     verbose=True,
        ...     temp_dir="./custom_temp"
        ... )
        >>>
        >>> # 从字典创建配置
        >>> config_data = {"size_threshold_percentage": 25.0}
        >>> config = AnalysisConfig(**config_data)
    """

    # ========== 大小分析配置 ==========
    size_threshold_percentage: float = Field(
        default=15.0,
        description="大小变化失败阈值百分比，超过此值将标记为FAILED",
        ge=0.0,  # 必须非负
        le=100.0,  # 不超过100%
        example=15.0,
    )

    size_warning_threshold_percentage: float = Field(
        default=12.0,
        description="大小变化警告阈值百分比，超过此值但未达到失败阈值时标记为WARNING",
        ge=0.0,
        le=100.0,
        example=12.0,
    )

    # ========== 结构分析配置 ==========
    forbidden_patterns: List[str] = Field(
        default_factory=lambda: [
            # 日志文件
            "*.log",
            "*.log.*",
            # 临时文件
            "*.tmp",
            "*.temp",
            "*.bak",
            "*.swp",
            "*.swo",
            "*~",
            # IDE和编辑器文件
            ".idea/",
            ".vscode/",
            ".vs/",
            "*.sublime-*",
            # 版本控制文件
            ".git/",
            ".svn/",
            ".hg/",
            ".bzr/",
            # Python编译文件
            "__pycache__/",
            "*.pyc",
            "*.pyo",
            "*.pyd",
            # 系统文件
            ".DS_Store",
            "Thumbs.db",
            "desktop.ini",
            # 构建产物
            "node_modules/",
            "dist/",
            "build/",
            "target/",
        ],
        description="禁止包含在发布包中的文件模式列表，支持通配符",
        example=["*.log", "*.tmp", ".git/"],
    )

    # ========== 解压配置 ==========
    temp_dir: str = Field(
        default="./temp/cmc_extract",
        description="临时解压目录路径，所有软件包将解压到此目录下",
        example="./temp/cmc_extract",
    )

    cleanup_temp_files: bool = Field(
        default=True,
        description="分析完成后是否自动清理临时文件，建议在生产环境中启用",
        example=True,
    )

    # ========== 输出配置 ==========
    verbose: bool = Field(
        default=False,
        description="是否启用详细输出模式，包含更多调试信息",
        example=False,
    )

    max_listed_files: int = Field(
        default=50,
        description="在报告中最多列出的文件数量，避免输出过长",
        ge=1,  # 至少显示1个文件
        le=1000,  # 不超过1000个文件
        example=50,
    )

    def validate_thresholds(self) -> None:
        """验证阈值配置的合理性

        确保警告阈值不大于失败阈值，保证逻辑的一致性。

        Raises:
            ValueError: 当阈值配置不合理时抛出
        """
        if self.size_warning_threshold_percentage > self.size_threshold_percentage:
            raise ValueError(
                f"警告阈值 ({self.size_warning_threshold_percentage}%) "
                f"不能大于失败阈值 ({self.size_threshold_percentage}%)"
            )

    def get_effective_patterns(self) -> List[str]:
        """获取有效的禁止文件模式

        过滤掉空字符串和重复的模式。

        Returns:
            List[str]: 清理后的模式列表
        """
        patterns = [p.strip() for p in self.forbidden_patterns if p.strip()]
        return list(set(patterns))  # 去重

    def is_file_forbidden(self, file_path: str) -> bool:
        """检查文件是否匹配禁止模式

        Args:
            file_path (str): 要检查的文件路径

        Returns:
            bool: 如果文件匹配任一禁止模式则返回True
        """
        import fnmatch

        normalized_path = file_path.replace("\\", "/")  # 统一路径分隔符

        for pattern in self.get_effective_patterns():
            if fnmatch.fnmatch(normalized_path, pattern):
                return True
            # 也检查文件名部分
            filename = normalized_path.split("/")[-1]
            if fnmatch.fnmatch(filename, pattern):
                return True

        return False


class MCPServerConfig(BaseModel):
    """MCP服务器配置模型

    包含FastMCP服务器的配置参数，控制服务器行为、工具启用状态、
    服务器信息等。这些配置影响MCP服务器的功能和对外接口。

    主要配置:
        1. 服务器基本信息（名称、版本）
        2. 工具启用开关（分析、比较、解压工具）
        3. 服务器行为配置

    使用示例:
        >>> # 默认配置
        >>> config = MCPServerConfig()
        >>>
        >>> # 自定义配置
        >>> config = MCPServerConfig(
        ...     server_name="自定义分析代理",
        ...     enable_extract_tool=False  # 禁用解压工具
        ... )
    """

    # ========== 服务器基本信息 ==========
    server_name: str = Field(
        default="CMC软件包分析代理",
        description="MCP服务器名称，在客户端连接时显示",
        min_length=1,
        max_length=100,
        example="CMC软件包分析代理",
    )

    server_version: str = Field(
        default="1.0.0",
        description="服务器版本号，遵循语义化版本规范",
        pattern=r"^\d+\.\d+\.\d+",  # 基本的版本号格式验证
        example="1.0.0",
    )

    # ========== 工具启用配置 ==========
    enable_analyze_tool: bool = Field(
        default=True,
        description="是否启用单包分析工具（analyze_package等）",
        example=True,
    )

    enable_compare_tool: bool = Field(
        default=True,
        description="是否启用包比较工具（compare_packages等）",
        example=True,
    )

    enable_extract_tool: bool = Field(
        default=True,
        description="是否启用包解压工具（extract_package等）",
        example=True,
    )

    def get_enabled_tools(self) -> List[str]:
        """获取启用的工具列表

        Returns:
            List[str]: 已启用的工具名称列表
        """
        tools = []

        if self.enable_analyze_tool:
            tools.extend(["analyze_package", "get_package_info"])

        if self.enable_compare_tool:
            tools.extend(
                ["compare_packages", "compare_packages_detailed", "quick_size_compare"]
            )

        if self.enable_extract_tool:
            tools.append("extract_package")

        # 系统工具总是启用
        tools.extend(["get_server_info", "check_server_health"])

        return tools

    def validate_configuration(self) -> None:
        """验证配置的合理性

        检查配置是否合理，如是否至少启用了一个功能工具。

        Raises:
            ValueError: 当配置不合理时抛出
        """
        if not any(
            [
                self.enable_analyze_tool,
                self.enable_compare_tool,
                self.enable_extract_tool,
            ]
        ):
            raise ValueError("至少需要启用一个功能工具")


# ========== 默认配置实例 ==========
DEFAULT_ANALYSIS_CONFIG = AnalysisConfig()
"""默认分析配置实例

这个实例包含了所有配置项的默认值，可以直接使用或作为自定义配置的基础。
在没有提供自定义配置时，系统将使用这个默认配置。
"""

DEFAULT_MCP_CONFIG = MCPServerConfig()
"""默认MCP服务器配置实例

这个实例包含了MCP服务器的默认配置，启用所有功能工具。
适合大多数使用场景，也可以作为自定义配置的参考。
"""


# ========== 配置加载函数 ==========
def load_config(config_dict: Dict[str, Any] = None) -> AnalysisConfig:
    """加载分析配置

    从字典数据创建AnalysisConfig实例。如果没有提供配置数据，
    返回默认配置。这个函数提供了配置加载的统一入口。

    Args:
        config_dict (Optional[Dict[str, Any]]): 配置数据字典。
            如果为None，返回默认配置。

    Returns:
        AnalysisConfig: 配置实例

    Raises:
        ValidationError: 当配置数据无效时抛出（由Pydantic）

    Example:
        >>> # 使用默认配置
        >>> config = load_config()
        >>>
        >>> # 从字典加载配置
        >>> config_data = {
        ...     "size_threshold_percentage": 20.0,
        ...     "verbose": True
        ... }
        >>> config = load_config(config_data)
        >>>
        >>> # 验证配置
        >>> config.validate_thresholds()
    """
    if config_dict is None:
        return DEFAULT_ANALYSIS_CONFIG

    # 创建配置实例，Pydantic会自动验证数据
    config = AnalysisConfig(**config_dict)

    # 执行额外的验证
    config.validate_thresholds()

    return config


def load_mcp_config(config_dict: Dict[str, Any] = None) -> MCPServerConfig:
    """加载MCP服务器配置

    从字典数据创建MCPServerConfig实例。

    Args:
        config_dict (Optional[Dict[str, Any]]): MCP配置数据字典

    Returns:
        MCPServerConfig: MCP服务器配置实例

    Example:
        >>> config_data = {
        ...     "server_name": "自定义分析代理",
        ...     "enable_extract_tool": False
        ... }
        >>> config = load_mcp_config(config_data)
    """
    if config_dict is None:
        return DEFAULT_MCP_CONFIG

    config = MCPServerConfig(**config_dict)
    config.validate_configuration()

    return config


def create_config_from_file(file_path: str) -> tuple[AnalysisConfig, MCPServerConfig]:
    """从JSON文件加载完整配置

    Args:
        file_path (str): JSON配置文件路径

    Returns:
        tuple: (AnalysisConfig, MCPServerConfig) 配置元组

    Raises:
        FileNotFoundError: 配置文件不存在
        json.JSONDecodeError: JSON格式错误
        ValidationError: 配置数据无效
    """
    import json
    from pathlib import Path

    config_file = Path(file_path)
    if not config_file.exists():
        raise FileNotFoundError(f"配置文件不存在: {file_path}")

    with open(config_file, "r", encoding="utf-8") as f:
        config_data = json.load(f)

    analysis_config = load_config(config_data.get("analysis"))
    mcp_config = load_mcp_config(config_data.get("mcp"))

    return analysis_config, mcp_config
