"""软件包信息数据模型

本模块定义了CMC软件包分析工具中使用的核心数据模型。这些模型基于Pydantic，
提供了数据验证、序列化和类型安全功能。

主要模型:
    - PackageInfo: 表示软件包的基本信息和元数据
    - FileEntry: 表示软件包内单个文件或目录的信息
    - DirectoryStructure: 表示软件包的完整目录结构

使用示例:
    >>> from pathlib import Path
    >>> package = PackageInfo(
    ...     name="my-app",
    ...     version="1.0.0",
    ...     file_path=Path("app.zip"),
    ...     size_bytes=1024
    ... )
    >>> print(package.name)  # "my-app"
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field


class PackageInfo(BaseModel):
    """软件包基本信息模型

    这个模型包含了软件包的所有基本信息，用于在分析过程中传递和存储
    软件包的元数据。支持JSON序列化，可以轻松集成到CI/CD流水线中。

    Attributes:
        name (str): 软件包名称，通常从文件名推断或用户指定
        version (str): 版本号，如"B-103"、"1.0.0"等
        file_path (Path): 软件包文件的完整路径
        size_bytes (int): 软件包文件的大小，以字节为单位
        extracted_path (Optional[Path]): 解压后的目录路径，初始为None
        created_at (datetime): 模型创建时间，自动生成

    Config:
        json_encoders: 定义了Path和datetime的JSON序列化方式

    使用示例:
        >>> from pathlib import Path
        >>> package = PackageInfo(
        ...     name="example-app",
        ...     version="B-102",
        ...     file_path=Path("/path/to/app.zip"),
        ...     size_bytes=2048
        ... )
        >>> package.json()  # 返回JSON字符串

    注意:
        - file_path必须指向一个实际存在的文件
        - size_bytes应该与实际文件大小一致
        - extracted_path在解压后由PackageExtractor设置
    """

    name: str = Field(
        ..., description="软件包名称，用于标识和显示", example="my-application"
    )

    version: str = Field(..., description="版本号，如B-103或1.0.0", example="B-103")

    file_path: Path = Field(
        ..., description="软件包文件的完整路径", example="/path/to/package.zip"
    )

    size_bytes: int = Field(
        ...,
        description="文件大小（字节），用于大小分析",
        example=1048576,
        ge=0,  # 大小不能为负数
    )

    extracted_path: Optional[Path] = Field(
        None,
        description="解压后的目录路径，由PackageExtractor设置",
        example="/tmp/extracted/my-app",
    )

    created_at: datetime = Field(
        default_factory=datetime.now, description="模型创建时间，用于追踪和日志"
    )

    class Config:
        """Pydantic配置类

        定义了模型的序列化行为：
        - Path对象序列化为字符串
        - datetime对象序列化为ISO格式字符串（带Z后缀）
        """

        json_encoders = {
            Path: str,  # Path对象转换为字符串
            datetime: lambda v: v.isoformat() + "Z",  # datetime转换为ISO格式
        }

    def is_extracted(self) -> bool:
        """检查软件包是否已解压

        Returns:
            bool: 如果已解压且解压目录存在则返回True，否则返回False
        """
        return self.extracted_path is not None and self.extracted_path.exists()

    def get_formatted_size(self) -> str:
        """获取格式化的文件大小

        Returns:
            str: 人类可读的文件大小，如"1.5 MB"
        """
        if self.size_bytes == 0:
            return "0 B"

        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(self.size_bytes)
        unit_index = 0

        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1

        if unit_index == 0:
            return f"{int(size)} {units[unit_index]}"
        else:
            return f"{size:.2f} {units[unit_index]}"


class FileEntry(BaseModel):
    """文件条目信息模型

    表示软件包内单个文件或目录的详细信息。在目录结构分析中，
    每个文件和目录都会创建一个FileEntry实例。

    Attributes:
        path (str): 文件的绝对路径
        size_bytes (int): 文件大小（字节），目录为0
        is_directory (bool): 是否为目录
        relative_path (str): 相对于包根目录的路径

    使用示例:
        >>> file_entry = FileEntry(
        ...     path="/tmp/extracted/app/main.py",
        ...     size_bytes=1024,
        ...     is_directory=False,
        ...     relative_path="app/main.py"
        ... )
        >>> print(file_entry)  # "[FILE] app/main.py (1024 bytes)"
    """

    path: str = Field(
        ...,
        description="文件的绝对路径，用于实际访问文件",
        example="/tmp/extracted/my-app/src/main.py",
    )

    size_bytes: int = Field(
        ..., description="文件大小（字节），目录通常为0", example=2048, ge=0
    )

    is_directory: bool = Field(
        ..., description="标识是否为目录，影响显示和处理方式", example=False
    )

    relative_path: str = Field(
        ...,
        description="相对于软件包根目录的路径，用于比较和显示",
        example="src/main.py",
    )

    def __str__(self) -> str:
        """返回文件条目的字符串表示

        Returns:
            str: 格式化的文件信息，如"[FILE] src/main.py (1024 bytes)"
        """
        prefix = "[DIR]" if self.is_directory else "[FILE]"
        return f"{prefix} {self.relative_path} ({self.size_bytes} bytes)"

    def get_extension(self) -> Optional[str]:
        """获取文件扩展名

        Returns:
            Optional[str]: 文件扩展名（不含点），目录返回None
        """
        if self.is_directory:
            return None

        ext = Path(self.relative_path).suffix
        return ext[1:] if ext else None

    def is_hidden(self) -> bool:
        """检查是否为隐藏文件或目录

        Returns:
            bool: 文件名以.开头则返回True
        """
        return Path(self.relative_path).name.startswith(".")


class DirectoryStructure(BaseModel):
    """目录结构信息模型

    包含软件包完整目录结构的统计信息和文件列表。这个模型是
    StructureAnalyzer分析结果的核心数据结构。

    Attributes:
        total_files (int): 文件总数（不含目录）
        total_directories (int): 目录总数
        total_size_bytes (int): 所有文件的总大小
        files (List[FileEntry]): 所有文件和目录的详细列表
        directories (List[str]): 目录路径列表（相对路径）

    使用示例:
        >>> structure = DirectoryStructure(
        ...     total_files=10,
        ...     total_directories=3,
        ...     total_size_bytes=5120,
        ...     files=[...],  # FileEntry列表
        ...     directories=["src", "config", "docs"]
        ... )
        >>> print(structure.get_summary())
    """

    total_files: int = Field(
        ..., description="文件总数（不包含目录）", example=25, ge=0
    )

    total_directories: int = Field(..., description="目录总数", example=5, ge=0)

    total_size_bytes: int = Field(
        ...,
        description="所有文件的总大小（字节）",
        example=10485760,  # 10MB
        ge=0,
    )

    files: List[FileEntry] = Field(
        default_factory=list, description="包含所有文件和目录的详细信息列表"
    )

    directories: List[str] = Field(
        default_factory=list, description="目录路径列表（相对路径），用于快速查找"
    )

    def get_summary(self) -> str:
        """获取结构摘要信息

        Returns:
            str: 包含文件数、目录数和总大小的摘要字符串

        Example:
            "文件: 25, 目录: 5, 总大小: 10485760 bytes"
        """
        return f"文件: {self.total_files}, 目录: {self.total_directories}, 总大小: {self.total_size_bytes} bytes"

    def get_files_by_extension(self, extension: str) -> List[FileEntry]:
        """根据扩展名获取文件列表

        Args:
            extension (str): 文件扩展名（不含点），如"py"、"txt"

        Returns:
            List[FileEntry]: 匹配扩展名的文件列表
        """
        return [
            file_entry
            for file_entry in self.files
            if not file_entry.is_directory and file_entry.get_extension() == extension
        ]

    def get_largest_files(self, limit: int = 10) -> List[FileEntry]:
        """获取最大的文件列表

        Args:
            limit (int): 返回的文件数量限制，默认10个

        Returns:
            List[FileEntry]: 按大小降序排列的文件列表
        """
        files_only = [f for f in self.files if not f.is_directory]
        return sorted(files_only, key=lambda f: f.size_bytes, reverse=True)[:limit]

    def has_file(self, relative_path: str) -> bool:
        """检查是否包含指定路径的文件

        Args:
            relative_path (str): 要检查的文件相对路径

        Returns:
            bool: 如果文件存在返回True
        """
        return any(f.relative_path == relative_path for f in self.files)

    def get_directory_count(self) -> int:
        """获取目录数量（包含根目录下的直接子目录）

        Returns:
            int: 目录总数
        """
        return len([f for f in self.files if f.is_directory])

    def get_formatted_total_size(self) -> str:
        """获取格式化的总大小

        Returns:
            str: 人类可读的总大小，如"10.5 MB"
        """
        if self.total_size_bytes == 0:
            return "0 B"

        units = ["B", "KB", "MB", "GB", "TB"]
        size = float(self.total_size_bytes)
        unit_index = 0

        while size >= 1024 and unit_index < len(units) - 1:
            size /= 1024
            unit_index += 1

        if unit_index == 0:
            return f"{int(size)} {units[unit_index]}"
        else:
            return f"{size:.2f} {units[unit_index]}"
