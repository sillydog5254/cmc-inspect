### **面向 AI 助手的项目提示**

**项目标题：** 用于 CI/CD 质量门禁的自动化软件包分析代理

**1. 项目上下文**

我们公司有一个内部的软件包管理平台，名为 **CMC (Cloud Manage Configuration)**。软件开发遵循一套特定的版本管理体系：

  * **B版本 (构建版本):** 由我们的 CI 系统为每次构建自动生成。这些是开发构建版。
  * **C版本 (候选版本):** 一个被提拔用于进一步测试的B版本，旨在成为最终的发布版。
  * **CB (持续构建):** 我们的 CI/CD 系统（如 Jenkins/GitLab CI），它负责自动化构建和部署流程。

本项目旨在创建一个“代理程序”（agent），它将作为一个自动化的质量门禁。它会在 CB 系统中运行，用于在 B 版本被提升为 C 版本之前对其进行审查。

**2. 核心目标**

开发一个 Python 命令行代理程序，它能够自动分析一个新创建的软件包（B版本）。该代理程序会将其与前一个版本进行比较，以检测其**目录结构**和**软件包大小**中的异常。我们的目标是尽早发现打包错误，并阻止有问题的构建在 CI/CD 流水线中继续进行。最终必须输出一份结构化的集成报告。

**3. 清晰的需求描述**



**需求：需要实现的分析检查项**

代理程序需要对解压后的软件包内容执行两项主要检查：

  * **A. 目录结构分析：**

      * 对比 `current-version` 和 `previous-version` 的文件/目录树。
      * 识别并列出所有**新增**的文件和目录。
      * 识别并列出所有**被删除**的文件和目录。
      * **（可选加分项）** 检查是否存在被禁止的文件/模式（例如 `*.log`, `*.tmp`, `.idea/`）。

  * **B. 软件包大小分析：**

      * 计算 `current-version` 软件包文件的总大小。
      * 将其与 `previous-version` 软件包文件的总大小进行比较。
      * 计算大小变化的百分比。
      * 如果大小变化超过一个可配置的阈值（例如 `±15%`），则标记为警告或失败。

**需求：输出 - 集成报告**

代理程序的最终输出必须是一个打印到标准输出的、结构化的 **JSON 对象**。这使得 CB 系统可以轻松解析它。报告还应包含一份人类可读的摘要。

  * **JSON 报告结构：**
    ```json
    {
      "analysis_info": {
        "current_version": "B-103",
        "previous_version": "B-102",
        "timestamp_utc": "2025-08-07T12:00:00Z"
      },
      "overall_status": "FAILED", // 可能的值: "PASSED", "WARNING", "FAILED"
      "size_check": {
        "status": "FAILED",
        "current_size_bytes": 15000000,
        "previous_size_bytes": 10000000,
        "change_percentage": 50.0
      },
      "structure_check": {
        "status": "WARNING",
        "added_files": ["/config/new_feature.xml", "/lib/extra_lib.jar"],
        "deleted_files": ["/config/old_setting.properties"]
      },
      "summary": "检查失败。软件包大小增加50%（超出15%阈值）。目录结构变更：新增2个文件，删除1个文件。"
    }
    ```
  * 如果任一检查项失败，`overall_status` 应为 `FAILED`；如果任一检查项是警告，则为 `WARNING`；否则为 `PASSED`。


"fastmcp>=0.2.0",
    "pydantic>=2.5.0",
    "typing-extensions>=4.8.0",
    "pathlib2>=2.3.0",