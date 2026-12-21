# Bacterial serotype typing

这是 `SerotypeTyping` 的 Agent 包装目录，接收单个样本的 FASTQ 或组装基因组 FASTA，使用指定的 SeqSero2 或 ECTyper 进行血清型分析。

## 文件与入口

本目录只有一个 WDL：`workflow.wdl`，由 `runner.yaml` 的 `workflow` 字段明确指定。

- `workflow.wdl`：从 `wdl2agent更新/mlst/serotype.wdl` 原样复制，仅统一文件名，内容未修改；
- `inputs.json` 保存非文件配置，已移除固定的示例样本路径。
- `runner.yaml`：Agent 的文件输入、参数及五项输出映射；
- `options.json`：沿用 `metagenomic_growth_rate_Calculation` 的 Cromwell 输出选项。

原流程已有 `CollectSerotype` 汇总任务，本包装直接复用，不新增分析或打包任务。

## 输入与模式切换

| Agent 输入名 | WDL 输入键 | 用途 |
| --- | --- | --- |
| `read1` | `SerotypeTyping.fastq_r1` | 单端 reads 或双端 read 1 |
| `read2` | `SerotypeTyping.fastq_r2` | 可选双端 read 2，与 read 1 一起提供 |
| `assembly` | `SerotypeTyping.assembly` | 已组装核酸 FASTA |

reads 接受 `.fastq`、`.fq` 及其 gzip 文件；assembly 接受未压缩的 `.fasta`、`.fa`、`.fna`、`.fas`。

仅提供 `assembly` 时，Agent 通过 `fallback_input_slot` 将该文件作为主输入，保留原有的字段映射。

样本文件仅取自本次会话。单端使用 `read1`，双端使用 `read1` 和 `read2`，组装文件使用 `assembly`。每次只选择一种模式。

原任务的输入分支优先使用 assembly；缺少 assembly 和 R1 时会报错。`ValidateSerotypeTool` 负责校验工具名称，本包装保留原输入分支逻辑，未增加新的互斥校验。

## 工具选择和默认参数

`tool` 只能是 `seqsero2` 或 `ectyper`，runner 的 `choices` 与原校验任务一致。原 JSON 默认 `seqsero2`，`sample_id` 默认 `Ecoli`，均保留原值。`sample_id` 是标签，不决定使用哪一个工具；运行前应根据实际样本选择合适的工具。

- `seqsero2`：原任务根据输入选择单端、双端或 assembly 模式，运行 `SeqSero2_package.py`，并提取结果表与日志；
- `ectyper`：原任务将双端 reads 合并为同一个 FASTQ 输入，或直接使用 assembly，再调用 `/usr/local/bin/ectyper-readonly`。

每次只运行 `tool` 指定的工具。汇总表由原 `CollectSerotype` 任务生成，列为 `sample_id`、`tool`、`serotype`、`o_antigen`、`h_antigen`；完整工具字段以对应原始结果表为准。

镜像配置以原 JSON 为准：`cncb/serotype-typing:v1.1`。WDL 自身仍保留原来的 `v1.0` 回退默认值，runner 和本目录的输入 JSON 使用 `v1.1`，不修改源 WDL。其余资源沿用 `cpu=4`、`memory_gb=16`、`disk_gb=50`。

## 输出

| WDL 输出键 | Agent 收集路径 | 产生条件 |
| --- | --- | --- |
| `SerotypeTyping.serotype_summary_tsv` | `data/output/serotype.summary.tsv` | 必需，所选工具的统一汇总表 |
| `SerotypeTyping.seqsero2_result_tsv` | `data/output/seqsero2.result.tsv` | `tool=seqsero2` |
| `SerotypeTyping.seqsero2_log` | `data/output/seqsero2.log` | `tool=seqsero2` |
| `SerotypeTyping.ectyper_result_tsv` | `data/output/ectyper.result.tsv` | `tool=ectyper` |
| `SerotypeTyping.ectyper_log` | `data/output/ectyper.log` | `tool=ectyper` |

汇总表在原 WDL 中是 `File`，runner 设为 `required: true`；其余四项是 `File?`，runner 设为 `required: false`，允许未选择工具的输出缺失。

## 镜像资源和 Agent 使用

镜像需包含原任务调用的工具与环境，包括 SeqSero2 环境、ECTyper 环境、`/usr/local/bin/ectyper-readonly` 和 `python3`。ECTyper 分支还使用镜像内的以下两个参考文件，并将它们链接到任务工作目录：

- `/opt/ectyper-ref/EnteroRef_GTDBSketch_20231003_V2.msh`；
- `/opt/ectyper-ref/EnteroRef_GTDBSketch_20231003_V2.msh.txt`。

这些参考路径由原 WDL 固定使用；本包装不增加新的数据库参数。任务会设置自己的可写临时目录和缓存目录，相关处理均沿用原代码。本 workflow 直接执行血清型分型，不执行 reads 质控或组装。

Agent 目录标识为 `bacterial_serotype_typing`。样本文件由当前会话提供，`inputs.json` 只保存非文件配置。
