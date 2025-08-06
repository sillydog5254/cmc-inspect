"""软件包解压工具"""

import asyncio
import os
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from typing import Optional


class PackageExtractor:
    """软件包解压器"""

    def __init__(self, cleanup_on_error: bool = True):
        """
        初始化解压器

        Args:
            cleanup_on_error: 发生错误时是否清理临时文件
        """
        self.cleanup_on_error = cleanup_on_error

    async def extract(
        self, package_path: str, extract_dir: Optional[str] = None
    ) -> str:
        """
        解压软件包到指定目录

        Args:
            package_path: 软件包文件路径
            extract_dir: 解压目标目录，如果为None则使用临时目录

        Returns:
            解压后的目录路径

        Raises:
            FileNotFoundError: 软件包文件不存在
            ValueError: 不支持的文件格式
            OSError: 解压过程中的IO错误
        """
        package_file = Path(package_path)
        if not package_file.exists():
            raise FileNotFoundError(f"软件包文件不存在: {package_path}")

        # 确定解压目录
        if extract_dir is None:
            extract_dir = tempfile.mkdtemp(prefix="cmc_extract_")

        extract_path = Path(extract_dir)

        try:
            # 如果目录存在，先清理
            if extract_path.exists():
                shutil.rmtree(extract_path)
            extract_path.mkdir(parents=True, exist_ok=True)

            # 根据文件扩展名选择解压方法
            file_ext = package_file.suffix.lower()

            if file_ext == ".zip":
                await self._extract_zip(package_path, str(extract_path))
            elif file_ext in [".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz"]:
                await self._extract_tar(package_path, str(extract_path))
            elif file_ext in [".7z"]:
                await self._extract_7z(package_path, str(extract_path))
            else:
                # 如果不是压缩包，可能是单个文件，直接复制
                if package_file.is_file():
                    destination = extract_path / package_file.name
                    shutil.copy2(package_path, destination)
                else:
                    raise ValueError(f"不支持的文件格式: {file_ext}")

            return str(extract_path)

        except Exception as e:
            # 如果发生错误且需要清理，删除解压目录
            if self.cleanup_on_error and extract_path.exists():
                try:
                    shutil.rmtree(extract_path)
                except OSError:
                    pass  # 忽略清理错误

            raise OSError(f"解压软件包失败: {str(e)}") from e

    async def _extract_zip(self, zip_path: str, extract_dir: str) -> None:
        """
        解压ZIP文件

        Args:
            zip_path: ZIP文件路径
            extract_dir: 解压目录
        """

        def _extract():
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                # 检查ZIP文件是否损坏
                bad_file = zip_ref.testzip()
                if bad_file:
                    raise ValueError(f"ZIP文件损坏，坏文件: {bad_file}")

                zip_ref.extractall(extract_dir)

        # 在线程池中执行解压操作
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _extract)

    async def _extract_tar(self, tar_path: str, extract_dir: str) -> None:
        """
        解压TAR文件（支持gzip, bzip2, xz压缩）

        Args:
            tar_path: TAR文件路径
            extract_dir: 解压目录
        """

        def _extract():
            with tarfile.open(tar_path, "r:*") as tar_ref:
                # 安全检查：防止路径遍历攻击
                for member in tar_ref.getmembers():
                    if os.path.isabs(member.name) or ".." in member.name:
                        raise ValueError(f"不安全的文件路径: {member.name}")

                tar_ref.extractall(extract_dir)

        # 在线程池中执行解压操作
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _extract)

    async def _extract_7z(self, archive_path: str, extract_dir: str) -> None:
        """
        解压7z文件（需要py7zr库）

        Args:
            archive_path: 7z文件路径
            extract_dir: 解压目录
        """
        try:
            import py7zr
        except ImportError:
            raise ValueError("解压7z文件需要安装py7zr库: pip install py7zr")

        def _extract():
            with py7zr.SevenZipFile(archive_path, mode="r") as archive:
                archive.extractall(path=extract_dir)

        # 在线程池中执行解压操作
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, _extract)

    @staticmethod
    def get_supported_formats() -> list[str]:
        """
        获取支持的文件格式列表

        Returns:
            支持的文件扩展名列表
        """
        return [".zip", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz", ".7z"]

    @staticmethod
    def is_supported_format(file_path: str) -> bool:
        """
        检查文件格式是否受支持

        Args:
            file_path: 文件路径

        Returns:
            是否支持该格式
        """
        file_ext = Path(file_path).suffix.lower()
        return file_ext in PackageExtractor.get_supported_formats()

    @staticmethod
    def cleanup_directory(directory_path: str) -> bool:
        """
        清理目录

        Args:
            directory_path: 要清理的目录路径

        Returns:
            是否清理成功
        """
        try:
            if Path(directory_path).exists():
                shutil.rmtree(directory_path)
            return True
        except OSError:
            return False
