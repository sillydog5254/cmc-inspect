"""基础测试模块"""

import tempfile
import zipfile
from pathlib import Path

import pytest

from cmc_inspect.analyzers.size import SizeAnalyzer
from cmc_inspect.config import AnalysisConfig
from cmc_inspect.models.package_info import PackageInfo


class TestBasicFunctionality:
    """基础功能测试"""

    def test_package_info_creation(self):
        """测试PackageInfo对象创建"""
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
            test_file = Path(f.name)

        try:
            # 写入一些内容
            test_file.write_bytes(b"test content")

            # 创建PackageInfo
            package_info = PackageInfo(
                name="test-package",
                version="1.0.0",
                file_path=test_file,
                size_bytes=test_file.stat().st_size,
            )

            assert package_info.name == "test-package"
            assert package_info.version == "1.0.0"
            assert package_info.file_path == test_file
            assert package_info.size_bytes > 0

        finally:
            test_file.unlink(missing_ok=True)

    def test_size_analyzer_format(self):
        """测试大小格式化功能"""
        config = AnalysisConfig()
        analyzer = SizeAnalyzer(config)

        # 测试不同大小的格式化
        assert analyzer._format_size(0) == "0 B"
        assert analyzer._format_size(1024) == "1.00 KB"
        assert analyzer._format_size(1024 * 1024) == "1.00 MB"
        assert analyzer._format_size(1536) == "1.50 KB"

    def test_config_defaults(self):
        """测试默认配置"""
        config = AnalysisConfig()

        assert config.size_threshold_percentage == 15.0
        assert config.size_warning_threshold_percentage == 12.0
        assert config.cleanup_temp_files is True
        assert "*.log" in config.forbidden_patterns
        assert "*.tmp" in config.forbidden_patterns

    @pytest.mark.asyncio
    async def test_size_analyzer_basic(self):
        """测试大小分析器基础功能"""
        # 创建测试文件
        with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as f:
            test_file = Path(f.name)

        try:
            # 写入测试内容
            test_content = b"test content for size analysis"
            test_file.write_bytes(test_content)

            # 创建PackageInfo
            package_info = PackageInfo(
                name="test-package",
                version="1.0.0",
                file_path=test_file,
                size_bytes=test_file.stat().st_size,
            )

            # 测试分析
            config = AnalysisConfig()
            analyzer = SizeAnalyzer(config)
            result = await analyzer.analyze(package_info)

            assert result["size_bytes"] == len(test_content)
            assert "formatted_size" in result
            assert "size_mb" in result

        finally:
            test_file.unlink(missing_ok=True)


class TestZipCreation:
    """ZIP文件创建测试辅助"""

    @staticmethod
    def create_test_zip(content_files: dict, zip_path: Path):
        """
        创建测试用的ZIP文件

        Args:
            content_files: 文件内容字典 {文件路径: 文件内容}
            zip_path: ZIP文件路径
        """
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file_path, content in content_files.items():
                if isinstance(content, str):
                    content = content.encode("utf-8")
                zf.writestr(file_path, content)


# 测试运行函数
if __name__ == "__main__":
    pytest.main([__file__, "-v"])
