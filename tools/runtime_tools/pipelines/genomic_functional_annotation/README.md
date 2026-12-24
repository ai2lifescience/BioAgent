# Genome functional annotation

这是 `FuncAssembly` 的 Agent 包装目录，用于对单个已组装基因组进行基因注释、功能注释、耐药基因、毒力因子及移动遗传元件注释。

## 文件与入口

本目录只有一个 WDL：`workflow.wdl`，由 `runner.yaml` 中的 `workflow` 字段明确指定。

- `workflow.wdl`：从 `wdl2agent更新/funcAssembly_Reads/funcAssembly/funcassembly.wdl` 原样复制，仅统一文件名，未修改内容；
- `inputs.json`：从同一源目录的 `input.json` 原样复制，保留全部样本、输入文件、数据库、镜像和资源配置；
- `runner.yaml`：Agent 的 FASTA 输入、参数和五项输出映射；
- `options.json`：沿用 `metagenomic_growth_rate_Calculation` 的 Cromwell 输出选项。

## 输入与参数

`genome_fasta` 是必填的已组装核酸 FASTA，runner 接受 `.fasta`、`.fa`、`.fna` 和 `.fas`。原输入示例保留为：

```json
"FuncAssembly.genome_fasta": "/data/wutt/xjp/testdata/genome_fasta/GCF_000006765.1_ASM676v1_genomic.fna"
```

`sample_id` 沿用原配置的 `example`。运行前应确认示例路径在 Cromwell 环境中可读，或替换为本次使用的文件路径。Agent 对文件上传、参数与默认输入的覆盖行为，需以部署的加载逻辑为准。

原 WDL 的全部输入均在 runner 中有对应映射：FASTA 通过 `inputs` 声明，其余参数通过 `param_overrides` 声明。默认值优先沿用原 `input.json`；原 JSON 未写出的参数沿用 WDL 默认值。空字符串、字符串版本号和布尔值保留各自的数据类型。

## 模块和依赖关系

| 开关 | 作用 | 依赖与说明 |
| --- | --- | --- |
| `do_annotation` | Bakta 基因组注释 | 生成后续任务可用的蛋白及 GFF 等中间文件 |
| `do_function` | eggNOG-mapper 功能注释 | 同时要求 `do_annotation=true`；使用 Bakta 蛋白 FASTA |
| `do_arg` | ABRicate / MEGARes 注释 | 可使用 Bakta 的 GFF 基因上下文 |
| `do_vf` | ABRicate / VFDB-core 注释 | 可使用 Bakta 的 GFF 基因上下文 |
| `do_mge_identify` | 移动遗传元件注释 | 调用配置的 geNomad、ISEScan、IntegronFinder 和 CheckV；可与 Bakta 并行 |

上述开关沿用原配置，默认均为 `true`。`genomad_enabled`、`isescan_enabled`、`integronfinder_enabled` 和 `checkv_enabled` 等子工具开关及分析参数也保留原值。

原文件虽然定义了 `MgeTracking` 任务及相关配置，但 `FuncAssembly` workflow 没有调用该任务，且生成配置时将 `do_mge_tracking` 固定为 `false`。本包装保留这些原始定义，不启用跨样本追踪，也不将追踪结果声明为本 pipeline 的输出。

## 输出

| WDL 输出键 | Agent 收集路径 | 产生条件 |
| --- | --- | --- |
| `FuncAssembly.vf_hits_tsv` | `data/output/vf_hits.tsv` | `do_vf=true` |
| `FuncAssembly.arg_hits_tsv` | `data/output/arg_hits.tsv` | `do_arg=true` |
| `FuncAssembly.gene_annotations_tsv` | `data/output/gene_annotations.tsv` | `do_annotation=true` 且 `do_function=true` |
| `FuncAssembly.mge_calls_tsv` | `data/output/all_mge_calls.tsv` | `do_mge_identify=true` |
| `FuncAssembly.annotation_svg` | `data/output/annotation.svg` | 已执行 Bakta 且实际生成 SVG |

原 WDL 将这五项输出都声明为 `File?`，runner 对应全部使用 `required: false`。关闭模块后缺少对应文件是正常情况；原 WDL 也允许某些成功注释的输入不生成 SVG。中间任务中的 GFF、蛋白 FASTA、归档、status 和 QC 文件没有被提升为 workflow 输出，本包装不额外添加这些输出。

## 数据库、镜像和运行环境

原 JSON 中的数据库路径全部保留，包括 Bakta、eggNOG、geNomad、CheckV、ABRicate 的 ARG/VF 数据库，以及对应的 metadata 和 manifest。这些输入在 WDL 中使用 `String` 路径，需由部署环境挂载到任务容器中，不会作为 `File` 输入由 Cromwell 自动本地化。

各任务沿用原配置的镜像：

- `docker_python`：`cncb/funcassembly-python:v1`；
- `docker_bakta`：`cncb/funcassembly-bakta:v1`；
- `docker_eggnog`：`cncb/funcassembly-eggnog:v1`；
- `docker_abricate`：`cncb/funcassembly-abricate:v1`；
- `docker_mge`：`cncb/funcassembly-mge:v1`。

原配置中的 `docker_align` 也保留，但当前 workflow 未调用使用它的追踪任务。`pipeline_dir` 默认 `/opt/funcassembly`，`scripts_dir` 默认 `/app/scripts`；相关镜像需包含各任务使用的流程代码、`generate_config.py` 和 `run_module.sh`。

默认 `threads=8`，各分析任务的 CPU、内存和磁盘仍由 WDL 中的 `cpu_*`、`mem_*_gb` 和 `disk_gb` 控制。Bakta、功能注释和 MGE 任务默认各配置 64 GB 内存，ABRicate 任务各配置 16 GB；并行运行时总资源需求会高于单个任务。

## Agent 使用

注册名称为 `pipeline_name: funcassembly`，目录名为 `genomic_functional_annotation`。将本目录放入 Agent 的 pipeline 目录，确认 Cromwell、对应镜像、数据库挂载及输入 FASTA 可用，再提交任务。若直接提交 Cromwell，使用本目录的 `workflow.wdl`、`inputs.json` 和 `options.json`。
