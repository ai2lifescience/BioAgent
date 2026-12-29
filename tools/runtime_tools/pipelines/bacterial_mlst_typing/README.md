# Bacterial MLST typing

这是 `MlstTyping` 的 Agent 包装目录，用于对单个细菌样本进行多位点序列分型：FASTQ 输入使用 stringMLST，已组装基因组 FASTA 使用 `mlst`。

## 文件与入口

本目录只有一个 WDL：`workflow.wdl`，由 `runner.yaml` 的 `workflow` 字段明确指定。

- `workflow.wdl`：从 `wdl2agent更新/mlst/mlst.wdl` 原样复制，仅统一文件名，内容未修改；
- `inputs.json` 保存非文件配置，已移除固定的示例样本路径。
- `runner.yaml`：Agent 的文件输入、参数和三个输出映射；
- `options.json`：沿用 `metagenomic_growth_rate_Calculation` 的 Cromwell 输出选项。

## 输入模式

两种输入模式必须选择其中一种。原 WDL 的 `ValidateMlstInputs` 会在分析前校验，runner 将三个文件字段保留为可选，以支持这两条路径。

| Agent 输入名 | WDL 输入键 | 用途 |
| --- | --- | --- |
| `read1` | `MlstTyping.fastq_r1` | 单端 FASTQ 或双端 read 1 |
| `read2` | `MlstTyping.fastq_r2` | 可选双端 read 2，必须与 read 1 一起提供 |
| `assembly` | `MlstTyping.assembly` | 已组装核酸 FASTA，与 reads 模式互斥 |

reads 接受 `.fastq`、`.fq` 及其 gzip 文件；assembly 接受未压缩的 `.fasta`、`.fa`、`.fna`、`.fas`。

仅提供 `assembly` 时，Agent 通过 `fallback_input_slot` 将该文件作为主输入，保留原有的字段映射。

样本文件仅取自本次会话。单端使用 `read1`，双端使用 `read1` 和 `read2`，组装文件使用 `assembly`。每次只选择一种模式。

## species 和数据库

FASTQ 模式下，用户只需选择样本物种 `species`。工作流自动读取 `inputs.json` 中预配置的 `MlstTyping.database_dir`，按以下前缀查找数据库：

```text
<database_dir>/<species>/db
```

原 WDL 会检查该前缀对应的 `db_35.txt` 和 `db_profile.txt`，并将数据库文件链接到任务工作目录供 stringMLST 使用。`database_dir` 是容器内可见的 `String` 路径，数据库需要预先挂载，不会由 Cromwell 将整个目录作为 `File` 自动本地化。

请核对样本标签和物种设置。默认的 `sample_id` 与 `species` 沿用原示例，两者并不一致。Agent 不从文件名推断物种。

assembly 模式运行的是 `mlst --nopath`，不向该命令传入 `database_dir` 或强制 scheme。该模式下 `species` 仅写入汇总表，不代表工作流自动识别出的物种；`species` 和 `database_dir` 均可留空。实际使用的分型资源需在镜像运行环境中可用。

## 输出

| WDL 输出键 | Agent 收集路径 | 内容 |
| --- | --- | --- |
| `MlstTyping.mlst_result_tsv` | `data/output/mlst.raw.tsv` | 所选工具的原始分型结果，格式随输入模式而异 |
| `MlstTyping.mlst_summary_tsv` | `data/output/mlst.summary.tsv` | 统一列名的汇总表 |
| `MlstTyping.mlst_log` | `data/output/mlst.log` | stringMLST 或 `mlst` 的运行日志 |

三个输出在原 WDL 中都是必需的 `File`，runner 均设为 `required: true`。汇总表列为 `sample_id`、`input_type`、`species`、`scheme`、`sequence_type`、`alleles`；FASTQ 模式中的 `scheme` 按原代码留空，assembly 模式从 `mlst` 结果取得 scheme 和 ST。

## 运行环境与 Agent 使用

默认镜像沿用 `cncb/mlst-typing:v1.0`，需包含原 WDL 调用的 `stringMLST.py`、`mlst` 和 `python3` 等工具。资源参数沿用原输入：`cpu=4`、`memory_gb=8`、`disk_gb=30`。本 workflow 直接执行分型，不进行 reads 质控或组装。

Agent 目录标识为 `bacterial_mlst_typing`。样本文件由当前会话提供，`inputs.json` 只保存非文件配置。
