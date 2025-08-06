"""分析器基础抽象类模块

本模块定义了所有分析器的基础抽象类BaseAnalyzer。它规定了分析器的
标准接口和共同行为，确保所有具体分析器都遵循一致的设计模式。

主要功能:
    - 定义分析器的抽象接口
    - 提供通用的配置管理
    - 实现共用的验证和元数据生成逻辑
    - 确保异步操作的一致性

设计模式:
    - 模板方法模式：定义分析流程的框架
    - 策略模式：不同分析器实现不同的分析策略
    - 配置注入：支持自定义配置

继承说明:
    所有具体分析器（如SizeAnalyzer、StructureAnalyzer）都必须继承
    此基类并实现analyze()和compare()方法。
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from ..config import AnalysisConfig
from ..models.package_info import PackageInfo


class BaseAnalyzer(ABC):
    """分析器抽象基类

    这是所有软件包分析器的基础类，定义了分析器的标准接口和通用行为。
    采用抽象基类模式，确保所有子类都实现必要的分析方法。

    设计原则:
        - 单一职责：每个分析器专注于特定类型的分析
        - 开放封闭：易于扩展新的分析器类型，无需修改现有代码
        - 依赖注入：通过配置对象注入分析参数
        - 异步支持：所有分析操作都是异步的，提高性能

    Attributes:
        config (AnalysisConfig): 分析配置对象，包含阈值、规则等参数

    Abstract Methods:
        analyze(): 分析单个软件包
        compare(): 比较两个软件包版本

    Usage:
        >>> class MyAnalyzer(BaseAnalyzer):
        ...     async def analyze(self, package_info):
        ...         # 实现具体的分析逻辑
        ...         return {"status": "PASSED"}
        ...
        ...     async def compare(self, current, previous):
        ...         # 实现具体的比较逻辑
        ...         return {"status": "PASSED", "changes": []}
        >>>
        >>> analyzer = MyAnalyzer()
        >>> result = await analyzer.analyze(package_info)
    """

    def __init__(self, config: Optional[AnalysisConfig] = None):
        """初始化分析器

        创建分析器实例时，可以传入自定义配置，或使用默认配置。
        配置对象包含了分析过程中需要的各种参数，如阈值、规则等。

        Args:
            config (Optional[AnalysisConfig]): 分析配置对象。
                如果为None，将使用DEFAULT_ANALYSIS_CONFIG。

        Example:
            >>> # 使用默认配置
            >>> analyzer = SizeAnalyzer()
            >>>
            >>> # 使用自定义配置
            >>> custom_config = AnalysisConfig(size_threshold_percentage=20.0)
            >>> analyzer = SizeAnalyzer(custom_config)
        """
        # 延迟导入避免循环依赖
        from ..config import DEFAULT_ANALYSIS_CONFIG

        self.config = config or DEFAULT_ANALYSIS_CONFIG

    @abstractmethod
    async def analyze(self, package_info: PackageInfo) -> Dict[str, Any]:
        """执行单个软件包的分析

        这是核心的分析方法，每个具体分析器必须实现此方法。
        方法接收一个PackageInfo对象，执行相应的分析逻辑，
        返回包含分析结果的字典。

        Args:
            package_info (PackageInfo): 要分析的软件包信息，必须包含
                有效的文件路径和基本元数据。如果需要分析解压后的内容，
                extracted_path字段也必须有效。

        Returns:
            Dict[str, Any]: 分析结果字典，通常包含：
                - status: 分析状态（PASSED/WARNING/FAILED）
                - 具体的分析数据（大小、文件列表等）
                - 元数据信息

        Raises:
            ValueError: 当传入的package_info包含无效数据时抛出
            FileNotFoundError: 当软件包文件或解压目录不存在时抛出
            PermissionError: 当没有权限访问文件时抛出
            OSError: 当发生其他I/O错误时抛出

        Implementation Notes:
            - 子类实现时应首先调用_validate_package_info()进行验证
            - 建议使用异步I/O操作处理大文件
            - 应该包含错误处理和日志记录
            - 返回的字典应包含足够的调试信息

        Example:
            >>> async def analyze(self, package_info: PackageInfo) -> Dict[str, Any]:
            ...     self._validate_package_info(package_info)
            ...
            ...     # 执行具体分析逻辑
            ...     size = package_info.size_bytes
            ...     status = "PASSED" if size < 1024*1024 else "WARNING"
            ...
            ...     return {
            ...         "status": status,
            ...         "size_bytes": size,
            ...         "analysis_metadata": self._get_analysis_metadata(package_info)
            ...     }
        """
        pass

    @abstractmethod
    async def compare(
        self, current: PackageInfo, previous: PackageInfo
    ) -> Dict[str, Any]:
        """比较两个版本的软件包

        这是比较分析的核心方法，用于检测两个软件包版本之间的差异。
        通常用于质量门禁场景，比较B版本与前一版本的变化。

        Args:
            current (PackageInfo): 当前版本（新版本）的软件包信息
            previous (PackageInfo): 前一版本（基准版本）的软件包信息

        Returns:
            Dict[str, Any]: 比较结果字典，通常包含：
                - status: 比较状态（PASSED/WARNING/FAILED）
                - current_*: 当前版本的数据
                - previous_*: 前一版本的数据
                - change_*: 变化信息（百分比、数量等）
                - 差异详情（新增、删除、修改的内容）

        Raises:
            ValueError: 当传入的PackageInfo对象无效时抛出
            FileNotFoundError: 当任一软件包文件不存在时抛出
            OSError: 当发生I/O错误时抛出

        Comparison Logic:
            1. 验证两个PackageInfo对象的有效性
            2. 提取各自的分析数据
            3. 计算变化量和变化百分比
            4. 根据配置的阈值确定状态
            5. 生成详细的变化报告

        Example:
            >>> async def compare(self, current, previous):
            ...     self._validate_package_info(current)
            ...     self._validate_package_info(previous)
            ...
            ...     current_size = current.size_bytes
            ...     previous_size = previous.size_bytes
            ...     change_pct = ((current_size - previous_size) / previous_size) * 100
            ...
            ...     status = "FAILED" if abs(change_pct) > self.config.size_threshold_percentage else "PASSED"
            ...
            ...     return {
            ...         "status": status,
            ...         "current_size_bytes": current_size,
            ...         "previous_size_bytes": previous_size,
            ...         "change_percentage": change_pct
            ...     }
        """
        pass

    def _validate_package_info(self, package_info: PackageInfo) -> None:
        """验证软件包信息的有效性

        这是一个通用的验证方法，检查PackageInfo对象是否包含有效数据。
        所有分析器在开始分析前都应该调用此方法进行验证。

        验证项目:
            1. 文件路径是否存在
            2. 文件大小是否为非负数
            3. 基本的数据一致性检查

        Args:
            package_info (PackageInfo): 要验证的软件包信息

        Raises:
            FileNotFoundError: 当software_package文件不存在时
            ValueError: 当数据无效时（如负数大小）

        Note:
            这是一个受保护的方法（_开头），仅供子类内部使用。
            可以根据需要在子类中重写以添加特定的验证逻辑。
        """
        # 检查文件是否存在
        if not package_info.file_path.exists():
            raise FileNotFoundError(f"软件包文件不存在: {package_info.file_path}")

        # 检查文件大小的合理性
        if package_info.size_bytes < 0:
            raise ValueError(f"软件包大小不能为负数: {package_info.size_bytes}")

        # 可以在这里添加更多验证逻辑，比如：
        # - 检查文件是否可读
        # - 验证文件格式
        # - 检查解压路径（如果需要）

    def _get_analysis_metadata(self, package_info: PackageInfo) -> Dict[str, Any]:
        """获取分析元数据

        生成包含分析上下文信息的元数据字典，用于日志记录、调试和审计。
        元数据不影响分析结果，但对问题追踪和性能监控很有帮助。

        Args:
            package_info (PackageInfo): 软件包信息

        Returns:
            Dict[str, Any]: 元数据字典，包含：
                - package_name: 软件包名称
                - package_version: 版本号
                - package_size: 文件大小
                - analyzer_type: 分析器类型（类名）
                - config: 当前使用的配置参数

        Usage:
            这个方法通常在analyze()和compare()方法中调用，
            将元数据包含在返回结果中。

        Example:
            >>> metadata = self._get_analysis_metadata(package_info)
            >>> print(metadata)
            {
                'package_name': 'my-app',
                'package_version': 'B-103',
                'package_size': 1048576,
                'analyzer_type': 'SizeAnalyzer',
                'config': {'size_threshold_percentage': 15.0, ...}
            }
        """
        return {
            "package_name": package_info.name,
            "package_version": package_info.version,
            "package_size": package_info.size_bytes,
            "analyzer_type": self.__class__.__name__,  # 获取具体分析器类名
            "config": self.config.model_dump(),  # 序列化配置对象
        }

    def get_analyzer_info(self) -> Dict[str, Any]:
        """获取分析器信息

        返回分析器的基本信息，用于调试和监控。

        Returns:
            Dict[str, Any]: 分析器信息字典
        """
        return {
            "analyzer_name": self.__class__.__name__,
            "analyzer_module": self.__class__.__module__,
            "config_summary": {
                "verbose": self.config.verbose,
                "temp_dir": self.config.temp_dir,
                "cleanup_temp_files": self.config.cleanup_temp_files,
            },
        }

    async def health_check(self) -> Dict[str, Any]:
        """健康检查

        检查分析器是否处于正常工作状态。

        Returns:
            Dict[str, Any]: 健康状态信息
        """
        try:
            # 检查配置是否有效
            config_valid = self.config is not None

            # 检查临时目录是否可用
            import os

            temp_dir_accessible = (
                os.access(self.config.temp_dir, os.W_OK)
                if os.path.exists(self.config.temp_dir)
                else False
            )

            return {
                "status": "healthy" if config_valid else "unhealthy",
                "analyzer_type": self.__class__.__name__,
                "config_valid": config_valid,
                "temp_dir_accessible": temp_dir_accessible,
                "temp_dir_path": self.config.temp_dir,
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "analyzer_type": self.__class__.__name__,
                "error": str(e),
                "error_type": type(e).__name__,
            }
