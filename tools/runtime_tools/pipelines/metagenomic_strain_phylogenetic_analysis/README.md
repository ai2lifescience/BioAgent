# Metagenomic strain phylogenetic analysis

这是 `StrainPhlAn` 多样本菌株系统发育分析的 Agent 包装目录。输入是多个样本已经生成的 consensus marker 文件，原始分析代码使用 StrainPhlAn4 按 clade 建树。

## 文件与运行入口

- `strain_phlan.input.json` 保存运行参数和数据库配置，不预填样本文件。
- `workflow.wdl`：本目录唯一的 WDL，也是 `runner.yaml` 中 `workflow` 字段指定的运行入口。它沿用原 WDL 的输入和分析任务，只新增一个结果打包任务及其调用、输出；
- `runner.yaml` 声明参数、文件输入和结果字段。
- `options.json`：沿用 `metagenomic_growth_rate_Calculation` 的 Cromwell 输出选项。

原始 WDL 保留在源目录 `wdl2agent更新/strain_pipline/strain_phlan.wdl`，本目录不另放 WDL 备份。

## 输入

- `consensus_markers` 为必需的非空文件数组。
- `sample_profiles`：可选的 MetaPhlAn profile 文件数组，默认 `[]`，用于在原结果中未找到 clade profile 时补取对应行；
- `reference_genome`：可选的参考基因组 FASTA；
- `task_name`：沿用原示例的 `test20260630`；
- `clade`：可选，未指定时处理可用 clade 列表中的全部 clade，指定时仅分析该 clade。

两个文件数组均通过 Agent 的文件输入字段传递。每个元素为当前会话的工作区相对路径，缺少必填数组时 Agent 会请求补充文件。

本流程接收已经生成的 marker 文件。原始 FASTQ 应先通过上游 `strain_meta.wdl` 或对应的 `strain-meta` Agent pipeline 生成每个样本的 consensus marker。原 WDL 使用空格展开 marker/profile 文件列表，文件名和路径应避免包含空格。

## 数据库和运行环境

数据库设置保留原输入值：

- `metaphlan_db_dir`：`/data/zhaomh/program/database/strain_database/metaphlan`；
- `metaphlan_db_index`：`mpa_vJan25_CHOCOPhlAnSGB_202503`。

数据库目录需在任务容器中可读，原 WDL 会检查 `<metaphlan_db_dir>/<metaphlan_db_index>.pkl`。上游 marker 和本次使用的数据库应匹配。输入 JSON 中的 `/data/...` 路径是原服务器路径，运行前需确认 Cromwell 可读取它们，或替换为部署环境中的实际文件路径。

默认镜像为 `cncb/strain-phlan:v1.0`，包含原任务调用的 `/app/scripts/list_available_clades.sh` 和 `/app/scripts/run_strainphlan.sh`；Agent 的打包任务还使用镜像内的 `tar`。默认 `threads=16`、`cpu=16`、`memory_gb=64`、`disk_gb=500`，均沿用原 JSON。

## 输出和 Agent 适配

原 WDL 输出一个 clade 列表和五组 `Array[File]`。为使 Agent 使用现有单文件输出合同收集所有 clade 的结果，入口 WDL 在原分析任务结束后增加 `CollectStrainPhlAnResults`，把已有结果打包；原建树命令、clade 选择逻辑、数据库路径和数组输出均保留。

Agent 收集两个文件：

- `data/output/print_clades_only.tsv`：可用 clade 及样本列表；
- `data/output/strainphlan_results.tar.gz`：包含 `strainphlan_results/` 目录，其内保留 clade 列表和全部实际生成的结果文件。

压缩包中的结果对应原 WDL 的五组数组：

| 原输出键 | 文件内容 |
| --- | --- |
| `strainphlan_best_tree` | `*bestTree*.StrainPhlAn4.tre` 建树结果 |
| `strainphlan_mutation` | `*.mutation` |
| `strainphlan_polymorphic` | `*.polymorphic` |
| `strainphlan_info` | `*.strainphlan.info` |
| `strainphlan_profile` | `*.strainphlan.profile.txt` |

未发现可用 clade 时，原流程会正常结束，五组数组为空；打包任务仍返回包含 clade 列表的压缩包。不要把“未生成树”直接判断为任务失败。某组结果是否存在，以原分析实际生成的文件为准。

## Agent 使用

Agent 目录标识为 `metagenomic_strain_phylogenetic_analysis`。文件字段在 `runner.yaml` 的 `inputs` 下声明。

直接提交 Cromwell 时也使用本目录的 `workflow.wdl`，输入文件为 `strain_phlan.input.json`；入口会额外返回 `StrainPhlAn.results_archive`。
