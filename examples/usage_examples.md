# CMC软件包分析工具使用示例

## 目录
- [CLI工具使用](#cli工具使用)
- [MCP服务器使用](#mcp服务器使用)
- [配置文件](#配置文件)
- [输出格式](#输出格式)

## CLI工具使用

### 1. 分析单个软件包

```bash
# 基本用法
cmc-inspect analyze package.zip

# 指定版本和输出格式
cmc-inspect analyze package.zip --version "B-103" --output-format json

# 使用自定义配置
cmc-inspect analyze package.zip --config config.json --verbose
```

### 2. 比较两个软件包版本

```bash
# 基本比较
cmc-inspect compare current.zip previous.zip

# 指定版本号
cmc-inspect compare current.zip previous.zip \
    --current-version "B-103" \
    --previous-version "B-102"

# JSON输出格式（符合README.md规范）
cmc-inspect compare current.zip previous.zip \
    --current-version "B-103" \
    --previous-version "B-102" \
    --output-format json

# 自定义阈值
cmc-inspect compare current.zip previous.zip \
    --size-threshold 10.0 \
    --temp-dir ./custom_temp
```

### 3. 启动MCP服务器

```bash
# 使用默认配置
cmc-inspect-server

# 使用自定义配置
cmc-inspect-server --config config.json

# 指定临时目录和阈值
cmc-inspect-server --temp-dir ./temp --size-threshold 20.0 --verbose
```

## MCP服务器使用

### 可用的MCP工具

#### 1. analyze_package
分析单个软件包的目录结构和大小。

```python
# MCP工具调用示例
{
  "name": "analyze_package",
  "arguments": {
    "package_path": "/path/to/package.zip",
    "package_name": "my-app",
    "package_version": "B-103",
    "temp_dir": "/tmp/analysis"
  }
}
```

#### 2. compare_packages
比较两个软件包版本（主要工具，输出README.md定义的JSON格式）。

```python
{
  "name": "compare_packages", 
  "arguments": {
    "current_package_path": "/path/to/current.zip",
    "previous_package_path": "/path/to/previous.zip",
    "current_version": "B-103",
    "previous_version": "B-102"
  }
}
```

#### 3. extract_package
解压软件包到指定目录。

```python
{
  "name": "extract_package",
  "arguments": {
    "package_path": "/path/to/package.zip",
    "extract_dir": "/tmp/extracted"
  }
}
```

#### 4. get_package_info
获取软件包基本信息（不解压）。

```python
{
  "name": "get_package_info",
  "arguments": {
    "package_path": "/path/to/package.zip"
  }
}
```

#### 5. quick_size_compare
快速比较两个软件包的大小（不解压）。

```python
{
  "name": "quick_size_compare",
  "arguments": {
    "current_package_path": "/path/to/current.zip", 
    "previous_package_path": "/path/to/previous.zip"
  }
}
```

#### 6. get_server_info
获取服务器信息和配置。

```python
{
  "name": "get_server_info",
  "arguments": {}
}
```

## 配置文件

### 配置文件格式 (config.json)

```json
{
  "analysis": {
    "size_threshold_percentage": 15.0,
    "size_warning_threshold_percentage": 12.0,
    "forbidden_patterns": [
      "*.log", "*.tmp", ".idea/", "__pycache__/"
    ],
    "temp_dir": "./temp/cmc_extract",
    "cleanup_temp_files": true,
    "verbose": false,
    "max_listed_files": 50
  },
  "mcp": {
    "server_name": "CMC软件包分析代理",
    "server_version": "1.0.0",
    "enable_analyze_tool": true,
    "enable_compare_tool": true
  }
}
```

### 配置说明

- `size_threshold_percentage`: 大小变化失败阈值（百分比）
- `size_warning_threshold_percentage`: 大小变化警告阈值（百分比）
- `forbidden_patterns`: 禁止的文件模式列表
- `temp_dir`: 临时解压目录
- `cleanup_temp_files`: 是否自动清理临时文件
- `max_listed_files`: 输出中最多列出的文件数量

## 输出格式

### JSON输出格式（符合README.md规范）

```json
{
  "analysis_info": {
    "current_version": "B-103",
    "previous_version": "B-102", 
    "timestamp_utc": "2025-08-07T12:00:00Z"
  },
  "overall_status": "WARNING",
  "size_check": {
    "status": "PASSED",
    "current_size_bytes": 12000000,
    "previous_size_bytes": 10000000,
    "change_percentage": 20.0,
    "threshold_percentage": 15.0
  },
  "structure_check": {
    "status": "WARNING",
    "added_files": ["/config/new_feature.xml"],
    "deleted_files": ["/config/old_setting.properties"],
    "forbidden_files": []
  },
  "summary": "检查警告。软件包大小增加20.0%。目录结构变更：新增1个文件，删除1个文件。"
}
```

### 文本输出格式

```
比较结果 - B-103 vs B-102
============================================================
总体状态: WARNING
摘要: 检查警告。软件包大小增加20.0%。目录结构变更：新增1个文件，删除1个文件。

大小检查: PASSED
  大小变化: +20.0% (阈值: ±15.0%)
  当前大小: 11.44 MB
  前一大小: 9.54 MB

结构检查: WARNING
  新增文件 (1): /config/new_feature.xml
  删除文件 (1): /config/old_setting.properties
```

## CI/CD集成示例

### Jenkins Pipeline

```groovy
pipeline {
    agent any
    stages {
        stage('Package Analysis') {
            steps {
                script {
                    // 比较当前构建与前一版本
                    def result = sh(
                        script: """
                            cmc-inspect compare \
                                ${WORKSPACE}/dist/current-build.zip \
                                ${WORKSPACE}/dist/previous-build.zip \
                                --current-version ${BUILD_NUMBER} \
                                --previous-version ${env.PREVIOUS_BUILD_NUMBER} \
                                --output-format json
                        """,
                        returnStdout: true,
                        returnStatus: true
                    )
                    
                    if (result != 0) {
                        error("软件包分析检查失败")
                    }
                }
            }
        }
    }
}
```

### GitHub Actions

```yaml
name: Package Analysis
on: [push, pull_request]

jobs:
  analyze:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.13'
          
      - name: Install CMC Inspector
        run: |
          pip install cmc-inspect
          
      - name: Analyze Package
        run: |
          cmc-inspect compare \
            ./dist/current.zip \
            ./dist/previous.zip \
            --current-version ${{ github.sha }} \
            --previous-version ${{ github.event.before }} \
            --output-format json
```

## 错误处理

### 常见错误及解决方案

1. **文件不存在错误**
   ```bash
   错误：软件包文件不存在: /path/to/package.zip
   ```
   解决：检查文件路径是否正确

2. **不支持的格式错误**
   ```bash
   错误：不支持的文件格式: .rar
   ```
   解决：使用支持的格式（.zip, .tar, .tar.gz, .7z等）

3. **权限错误**
   ```bash
   错误：解压软件包失败: Permission denied
   ```
   解决：检查临时目录权限或使用其他目录

4. **大小阈值超出**
   ```json
   {
     "overall_status": "FAILED",
     "size_check": {
       "status": "FAILED",
       "change_percentage": 25.0
     }
   }
   ```
   解决：检查软件包内容变化是否合理，或调整阈值设置