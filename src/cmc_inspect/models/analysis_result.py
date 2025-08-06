"""分析结果数据模型

本模块定义了CMC软件包分析工具的输出格式和结果模型。所有模型都严格按照
README.md中定义的JSON输出规范设计，确保与CI/CD系统的完美集成。

核心模型:
    - StatusType: 定义分析状态的类型（PASSED/WARNING/FAILED）
    - AnalysisInfo: 分析基本信息（版本、时间等）
    - SizeCheckResult: 大小分析结果
    - StructureCheckResult: 结构分析结果
    - AnalysisResult: 完整分析结果（主要输出模型）

JSON输出示例:
    {
      "analysis_info": {
        "current_version": "B-103",
        "previous_version": "B-102",
        "timestamp_utc": "2025-01-27T12:00:00Z"
      },
      "overall_status": "WARNING",
      "size_check": {...},
      "structure_check": {...},
      "summary": "检查警告。软件包大小增加5%..."
    }
"""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

# 定义状态类型，与README.md中的要求保持严格一致
# 这三种状态覆盖了所有可能的分析结果
StatusType = Literal["PASSED", "WARNING", "FAILED"]
"""分析状态类型定义

- PASSED: 所有检查通过，软件包可以安全地推广到下一阶段
- WARNING: 有变化但在可接受范围内，需要人工确认
- FAILED: 检查失败，存在严重问题，不应继续推广

这个类型定义确保了状态值的一致性和类型安全。
"""


class AnalysisInfo(BaseModel):
    """分析基础信息模型

    包含本次分析的元信息，如版本号、分析时间等。这些信息用于
    追踪和日志记录，帮助CI/CD系统了解分析的上下文。

    Attributes:
        current_version (str): 当前分析的版本号，如"B-103"
        previous_version (Optional[str]): 用于比较的前一版本号，单独分析时为None
        timestamp_utc (datetime): 分析执行的UTC时间，自动生成

    注意:
        - timestamp_utc使用UTC时间避免时区问题
        - JSON序列化时会自动转换为ISO格式字符串
        - previous_version为None表示这是单包分析而非比较分析
    """

    current_version: str = Field(
        ..., description="当前分析的软件包版本号", example="B-103"
    )

    previous_version: Optional[str] = Field(
        None, description="用于比较的前一版本号，单独分析时为None", example="B-102"
    )

    timestamp_utc: datetime = Field(
        default_factory=datetime.utcnow, description="分析执行时间（UTC），自动生成"
    )

    class Config:
        """Pydantic配置

        定义JSON序列化格式：
        - datetime自动转换为ISO格式字符串并添加Z后缀
        """

        json_encoders = {datetime: lambda v: v.isoformat() + "Z"}

    def get_analysis_type(self) -> str:
        """获取分析类型描述

        Returns:
            str: "比较分析"或"单包分析"
        """
        return "比较分析" if self.previous_version else "单包分析"

    def is_comparison_analysis(self) -> bool:
        """检查是否为比较分析

        Returns:
            bool: 如果是比较分析返回True，单包分析返回False
        """
        return self.previous_version is not None


class SizeCheckResult(BaseModel):
    """软件包大小检查结果模型

    包含软件包大小分析的完整结果，包括当前大小、变化百分比、
    阈值比较等。这是质量门禁的核心检查项之一。

    Attributes:
        status (StatusType): 大小检查的状态结果
        current_size_bytes (int): 当前软件包大小（字节）
        previous_size_bytes (Optional[int]): 前一版本大小，单包分析时为None
        change_percentage (Optional[float]): 大小变化百分比，正数表示增加
        threshold_percentage (float): 配置的阈值百分比，默认15.0

    状态判定规则:
        - 变化百分比 > threshold_percentage: FAILED
        - 变化百分比 > warning_threshold: WARNING
        - 其他情况: PASSED
    """

    status: StatusType = Field(..., description="大小检查状态，基于阈值比较确定")

    current_size_bytes: int = Field(
        ...,
        description="当前软件包文件大小（字节）",
        example=15728640,  # 15MB
        ge=0,
    )

    previous_size_bytes: Optional[int] = Field(
        None,
        description="前一版本软件包大小（字节），比较分析时有值",
        example=13631488,  # 13MB
        ge=0,
    )

    change_percentage: Optional[float] = Field(
        None, description="大小变化百分比，正数表示增加，负数表示减少", example=15.4
    )

    threshold_percentage: float = Field(
        default=15.0,
        description="配置的失败阈值百分比",
        example=15.0,
        gt=0,  # 阈值必须大于0
    )

    def get_size_change_description(self) -> str:
        """获取人类可读的大小变化描述

        Returns:
            str: 变化描述文本，如"软件包大小增加15.4%"

        Examples:
            >>> result.change_percentage = 15.4
            >>> result.get_size_change_description()
            "软件包大小增加15.4%"

            >>> result.change_percentage = -8.2
            >>> result.get_size_change_description()
            "软件包大小减少8.2%"
        """
        if self.change_percentage is None:
            return "无法计算变化"

        direction = "增加" if self.change_percentage > 0 else "减少"
        return f"软件包大小{direction}{abs(self.change_percentage):.1f}%"

    def is_size_increase(self) -> bool:
        """检查大小是否增加

        Returns:
            bool: 大小增加返回True，减少或无变化返回False
        """
        return self.change_percentage is not None and self.change_percentage > 0

    def exceeds_threshold(self) -> bool:
        """检查是否超出阈值

        Returns:
            bool: 变化超出阈值返回True
        """
        if self.change_percentage is None:
            return False
        return abs(self.change_percentage) > self.threshold_percentage

    def get_formatted_sizes(self) -> dict:
        """获取格式化的大小信息

        Returns:
            dict: 包含格式化大小字符串的字典
        """

        def format_size(size_bytes: int) -> str:
            """格式化字节大小为人类可读格式"""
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

        result = {"current_size": format_size(self.current_size_bytes)}

        if self.previous_size_bytes is not None:
            result["previous_size"] = format_size(self.previous_size_bytes)

        return result


class StructureCheckResult(BaseModel):
    """目录结构检查结果模型

    包含软件包目录结构变化的分析结果，包括新增文件、删除文件
    和禁止文件的检测。这是质量门禁的另一个核心检查项。

    Attributes:
        status (StatusType): 结构检查的状态结果
        added_files (List[str]): 新增文件的相对路径列表
        deleted_files (List[str]): 删除文件的相对路径列表
        forbidden_files (List[str]): 检测到的禁止文件列表

    状态判定规则:
        - 存在禁止文件: FAILED
        - 有文件变化但无禁止文件: WARNING
        - 无任何变化: PASSED
    """

    status: StatusType = Field(
        ..., description="结构检查状态，基于文件变化和禁止文件确定"
    )

    added_files: List[str] = Field(
        default_factory=list,
        description="新增文件的相对路径列表",
        example=["src/new_module.py", "config/new_config.json"],
    )

    deleted_files: List[str] = Field(
        default_factory=list,
        description="删除文件的相对路径列表",
        example=["old_file.txt", "deprecated/legacy.py"],
    )

    forbidden_files: List[str] = Field(
        default_factory=list,
        description="检测到的禁止文件列表（如*.log, *.tmp等）",
        example=["debug.log", "temp.tmp", ".DS_Store"],
    )

    def get_changes_summary(self) -> str:
        """获取结构变化的摘要描述

        生成包含所有变化类型的简洁摘要，用于显示和日志记录。

        Returns:
            str: 变化摘要文本，如"新增2个文件，删除1个文件，发现3个禁止文件"

        Examples:
            >>> result.added_files = ["a.py", "b.py"]
            >>> result.deleted_files = ["old.txt"]
            >>> result.forbidden_files = ["debug.log"]
            >>> result.get_changes_summary()
            "新增2个文件，删除1个文件，发现1个禁止文件"
        """
        changes = []
        if self.added_files:
            changes.append(f"新增{len(self.added_files)}个文件")
        if self.deleted_files:
            changes.append(f"删除{len(self.deleted_files)}个文件")
        if self.forbidden_files:
            changes.append(f"发现{len(self.forbidden_files)}个禁止文件")

        return "，".join(changes) if changes else "无结构变化"

    def has_changes(self) -> bool:
        """检查是否有结构变化

        Returns:
            bool: 有任何变化（新增、删除、禁止文件）返回True
        """
        return bool(self.added_files or self.deleted_files or self.forbidden_files)

    def has_forbidden_files(self) -> bool:
        """检查是否包含禁止文件

        Returns:
            bool: 包含禁止文件返回True
        """
        return bool(self.forbidden_files)

    def get_total_changes(self) -> int:
        """获取总变化数量

        Returns:
            int: 新增文件数 + 删除文件数
        """
        return len(self.added_files) + len(self.deleted_files)

    def get_change_details(self) -> dict:
        """获取详细的变化信息

        Returns:
            dict: 包含各类变化详细信息的字典
        """
        return {
            "added_count": len(self.added_files),
            "deleted_count": len(self.deleted_files),
            "forbidden_count": len(self.forbidden_files),
            "total_changes": self.get_total_changes(),
            "has_changes": self.has_changes(),
            "has_forbidden": self.has_forbidden_files(),
        }


class AnalysisResult(BaseModel):
    """完整软件包分析结果模型

    这是CMC软件包分析工具的核心输出模型，严格按照README.md中定义的
    JSON输出格式设计。它聚合了所有子分析结果，生成最终的质量门禁决策。

    这个模型的输出将直接用于CI/CD系统的质量门禁判断，因此格式的
    一致性和准确性至关重要。

    Attributes:
        analysis_info (AnalysisInfo): 分析基础信息（版本、时间等）
        overall_status (StatusType): 总体分析状态，基于所有子检查结果
        size_check (SizeCheckResult): 软件包大小检查的详细结果
        structure_check (StructureCheckResult): 目录结构检查的详细结果
        summary (str): 人类可读的分析摘要

    JSON输出示例:
        {
          "analysis_info": {
            "current_version": "B-103",
            "previous_version": "B-102",
            "timestamp_utc": "2025-01-27T12:00:00Z"
          },
          "overall_status": "FAILED",
          "size_check": {
            "status": "FAILED",
            "current_size_bytes": 15000000,
            "previous_size_bytes": 10000000,
            "change_percentage": 50.0,
            "threshold_percentage": 15.0
          },
          "structure_check": {
            "status": "WARNING",
            "added_files": ["new_file.py"],
            "deleted_files": [],
            "forbidden_files": []
          },
          "summary": "检查失败。软件包大小增加50%（超出15%阈值）。"
        }

    使用示例:
        >>> result = AnalysisResult(
        ...     analysis_info=AnalysisInfo(current_version="B-103"),
        ...     overall_status="PASSED",
        ...     size_check=SizeCheckResult(status="PASSED", current_size_bytes=1024),
        ...     structure_check=StructureCheckResult(status="PASSED"),
        ...     summary="检查通过。"
        ... )
        >>> print(result.to_json_output())
    """

    analysis_info: AnalysisInfo = Field(
        ..., description="分析基础信息，包含版本号和时间戳"
    )

    overall_status: StatusType = Field(
        ..., description="总体分析状态，由各项检查结果综合确定"
    )

    size_check: SizeCheckResult = Field(..., description="软件包大小检查的完整结果")

    structure_check: StructureCheckResult = Field(
        ..., description="目录结构检查的完整结果"
    )

    summary: str = Field(
        ...,
        description="人类可读的分析摘要，适合在报告中显示",
        example="检查通过。软件包大小减少2.3%。无结构变化。",
    )

    def to_json_output(self) -> str:
        """转换为标准JSON输出格式

        将分析结果转换为符合README.md规范的JSON字符串，
        用于标准输出到CI/CD系统。

        Returns:
            str: 格式化的JSON字符串，包含完整的分析结果

        Features:
            - 支持中文字符（ensure_ascii=False）
            - 美化格式（indent=2）
            - 符合README.md规范的字段名和结构

        Example:
            >>> result.to_json_output()
            '{\n  "analysis_info": {...},\n  "overall_status": "PASSED",\n  ...\n}'
        """
        import json

        return json.dumps(self.model_dump(), ensure_ascii=False, indent=2)

    @classmethod
    def create_failed_result(
        cls, error_message: str, current_version: str = "unknown"
    ) -> "AnalysisResult":
        """创建分析失败的结果对象

        当分析过程中发生错误时，使用此方法创建一个标准的失败结果。
        这确保了即使在异常情况下，也能返回符合格式要求的结果。

        Args:
            error_message (str): 错误描述信息，会包含在摘要中
            current_version (str): 当前版本号，默认为"unknown"

        Returns:
            AnalysisResult: 包含失败状态的完整结果对象

        Example:
            >>> result = AnalysisResult.create_failed_result(
            ...     "文件不存在", "B-103"
            ... )
            >>> result.overall_status
            "FAILED"
            >>> result.summary
            "分析失败：文件不存在"
        """
        return cls(
            analysis_info=AnalysisInfo(
                current_version=current_version, previous_version=None
            ),
            overall_status="FAILED",
            size_check=SizeCheckResult(
                status="FAILED",
                current_size_bytes=0,
                previous_size_bytes=None,
                change_percentage=None,
            ),
            structure_check=StructureCheckResult(status="FAILED"),
            summary=f"分析失败：{error_message}",
        )

    def determine_overall_status(self) -> StatusType:
        """根据各项检查结果确定总体状态

        基于大小检查和结构检查的结果，按照以下规则确定总体状态：
        1. 任一检查为FAILED -> 总体FAILED
        2. 任一检查为WARNING -> 总体WARNING
        3. 所有检查为PASSED -> 总体PASSED

        这个方法实现了严格的质量门禁逻辑：一票否决制。

        Returns:
            StatusType: 综合确定的总体状态

        Logic:
            - FAILED优先级最高（阻止发布）
            - WARNING次之（需要人工确认）
            - PASSED仅在所有检查都通过时返回

        Example:
            >>> result.size_check.status = "PASSED"
            >>> result.structure_check.status = "WARNING"
            >>> result.determine_overall_status()
            "WARNING"
        """
        # 检查是否有任何FAILED状态
        if (
            self.size_check.status == "FAILED"
            or self.structure_check.status == "FAILED"
        ):
            return "FAILED"

        # 检查是否有任何WARNING状态
        elif (
            self.size_check.status == "WARNING"
            or self.structure_check.status == "WARNING"
        ):
            return "WARNING"

        # 所有检查都是PASSED
        else:
            return "PASSED"

    def generate_summary(self) -> str:
        """生成人类可读的分析摘要

        根据分析结果自动生成简洁的中文摘要，用于报告显示和日志记录。
        摘要包含：
        1. 总体状态描述
        2. 大小变化信息（如果有）
        3. 结构变化信息（如果有）
        4. 阈值超出提醒（如果适用）

        Returns:
            str: 完整的分析摘要，以句号结尾

        Summary Format:
            "{状态描述}。{大小变化描述}。{阈值提醒}。{结构变化描述}。"

        Examples:
            >>> # 通过的情况
            "检查通过。软件包大小减少2.1%。无结构变化。"

            >>> # 警告的情况
            "检查警告。软件包大小增加8.5%。目录结构变更：新增2个文件。"

            >>> # 失败的情况
            "检查失败。软件包大小增加25.3%（超出15.0%阈值）。目录结构变更：发现3个禁止文件。"
        """
        # 状态到中文描述的映射
        status_desc = {
            "PASSED": "检查通过",
            "WARNING": "检查警告",
            "FAILED": "检查失败",
        }

        # 从状态描述开始构建摘要
        parts = [status_desc[self.overall_status]]

        # 添加大小变化描述（如果存在变化）
        if self.size_check.change_percentage is not None:
            parts.append(self.size_check.get_size_change_description())

            # 如果超出阈值，添加阈值提醒
            if (
                abs(self.size_check.change_percentage)
                > self.size_check.threshold_percentage
            ):
                parts.append(f"（超出{self.size_check.threshold_percentage}%阈值）")

        # 添加结构变化描述（如果有变化）
        structure_summary = self.structure_check.get_changes_summary()
        if structure_summary != "无结构变化":
            parts.append(f"目录结构变更：{structure_summary}")

        # 用句号连接所有部分，确保以句号结尾
        return "。".join(parts) + "。"

    def is_passed(self) -> bool:
        """检查分析是否通过

        Returns:
            bool: 总体状态为PASSED时返回True
        """
        return self.overall_status == "PASSED"

    def is_failed(self) -> bool:
        """检查分析是否失败

        Returns:
            bool: 总体状态为FAILED时返回True
        """
        return self.overall_status == "FAILED"

    def needs_manual_review(self) -> bool:
        """检查是否需要人工审查

        Returns:
            bool: 总体状态为WARNING时返回True
        """
        return self.overall_status == "WARNING"

    def get_detailed_report(self) -> dict:
        """获取详细报告信息

        Returns:
            dict: 包含所有分析细节的字典，适合详细日志记录
        """
        return {
            "summary": self.summary,
            "overall_status": self.overall_status,
            "analysis_type": self.analysis_info.get_analysis_type(),
            "timestamp": self.analysis_info.timestamp_utc.isoformat(),
            "size_details": {
                "status": self.size_check.status,
                "current_size": self.size_check.get_formatted_sizes()["current_size"],
                "change_percentage": self.size_check.change_percentage,
                "exceeds_threshold": self.size_check.exceeds_threshold(),
            },
            "structure_details": {
                "status": self.structure_check.status,
                "total_changes": self.structure_check.get_total_changes(),
                "has_forbidden_files": self.structure_check.has_forbidden_files(),
                "change_summary": self.structure_check.get_changes_summary(),
            },
        }
