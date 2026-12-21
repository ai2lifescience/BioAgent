# Metatranscriptomic growth rate calculation

这是 `StrainMTRAcV2` WDL 的 Agent 包装目录，用于结合单个参考基因组 FASTA，对宏转录组 reads 或已有 MGS 输入进行 mTRAc 生长率估计。

## 输入

- `assembly_fasta`：必填的单个参考基因组 FASTA，使用未压缩的 `.fasta`、`.fa`、`.fna` 或 `.fas` 文件。工作流会据此创建 mTRAc 数据库；
- `read1`：单端宏转录组 FASTQ，或双端 read 1，支持 `.fastq`、`.fq` 及其 gzip 文件；
- `read2`：可选的双端 read 2，必须与 `read1` 一起提供；
- `mgs_input`：已有的 MGS 文件，传给容器脚本的 `-m` 参数；文件格式需符合该脚本的要求。

通常选择 `read1`（以及可选的 `read2`）或 `mgs_input` 其中一条输入路径。由于原 WDL 同时支持 reads 和 MGS 输入，runner 将这三个字段保留为可选；提交前须确保至少提供 `read1` 或 `mgs_input`，且 `assembly_fasta` 始终必填。

样本文件从本次会话读取。`extra_mgs` 是可选的多文件输入，值为工作区相对路径的 JSON 数组。省略该字段时使用空数组。

## 工作步骤和输出

1. `BuildMTRAcDatabase` 使用 `assembly_fasta` 提取参考基因组 marker，创建 `assembly_db`；不同 marker 的数量须达到 `min_markers`（默认 127）。
2. `MTRAcSampleV2` 接收上一步的数据库文件，调用镜像中的 `/app/scripts/run_mtrac_sample.sh` 分析 reads 或 MGS 输入。
3. 工作流输出 `<sample_id>_mtrac_growth.csv`，由 Agent 收集为 `data/output/mtrac_growth.csv`，对应输出键 `growth_csv`。

本工作流直接进行 mTRAc 分析。输入 reads 如需接头去除、质量控制或宿主过滤，应先执行相应的上游 pipeline。

## 默认参数和部署要求

`sample_id` 沿用原输入示例的 `T1`。其余参数沿用 WDL 默认值：`min_markers=127`、`threads=16`、`cpu=16`、`memory_gb=64`、`disk_gb=200`，镜像为 `cncb/strain-mtrac:v2.0`。这些参数均可通过 runner 的 `param_overrides` 调整。

该镜像需要包含 `/opt/mtrac/mtrac.py`、`/opt/mtrac/databases/hmm`、`/opt/mtrac/databases/models` 和 `/app/scripts/run_mtrac_sample.sh`。数据库由 WDL 根据上传的参考 FASTA 在运行时构建，无需配置外部 CoPTR 索引或预建 mTRAc 数据库目录。部署时需确保 Cromwell 能启动该镜像并读取输入文件，同时按 Agent 的部署方式配置 `CROMWELL_URL` 和输入输出存储。

## Agent 使用与文件说明

Agent 目录标识为 `metatranscriptome_growth_rate_Calculation`。文件字段由 `runner.yaml` 映射到工作流输入。

- `strain_mtrac.wdl`：原始 WDL，runner 直接引用此文件；
- `runner.yaml`：Agent 的输入、参数和输出合同；
- `inputs.json` 保留运行参数，不预填示例样本文件。
- `options.json`：沿用已完成 pipeline 的 Cromwell 输出选项。
