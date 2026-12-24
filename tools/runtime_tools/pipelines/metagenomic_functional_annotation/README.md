# Metagenomic read functional annotation

这是 `FuncReads` 的 Agent 包装目录，用于对单个宏基因组 FASTQ 样本进行读段质控、功能注释、耐药基因、毒力因子和移动遗传元件家族分析，并可选运行 HUMAnN。

## 文件与入口

本目录只有一个 WDL：`workflow.wdl`，由 `runner.yaml` 中的 `workflow` 字段明确指定。

- `workflow.wdl`：从 `wdl2agent更新/funcAssembly_Reads/funcReads/funcreads.wdl` 原样复制，仅统一文件名，未修改内容；
- `inputs.json`：从同一源目录的 `input.json` 原样复制，保留全部 reads 路径、数据库路径、样本名、开关、镜像和资源参数；
- `runner.yaml`：Agent 的 FASTQ 输入、参数和单文件输出映射；
- `options.json`：沿用 `metagenomic_growth_rate_Calculation` 的 Cromwell 输出选项。

原流程已经包含 `Collect` 任务并生成 `results.tar.gz`，本包装直接复用，不新增打包任务或第二个 WDL。

## 输入

- `read1`：必填的单端 reads 或双端 read 1，映射到 `FuncReads.fastq_r1`；
- `read2`：可选的双端 read 2，映射到 `FuncReads.fastq_r2`；
- 两者接受 `.fastq`、`.fq`、`.fastq.gz` 和 `.fq.gz`。

原输入 JSON 保留以下示例路径：

```json
"FuncReads.fastq_r1": "/data/wutt/xjp/testdata/real_metagenome_fastq/SRR3405414_1.fastq.gz",
"FuncReads.fastq_r2": "/data/wutt/xjp/testdata/real_metagenome_fastq/SRR3405414_2.fastq.gz"
```

`sample_id` 沿用 `SRR3405414`。运行前需确认这些文件在 Cromwell 环境中可读，或替换为本次样本路径。单端输入须删除 `inputs.json` 中的 `FuncReads.fastq_r2`，或将其设为 `null`，避免继续使用示例 R2。Agent 对上传文件及默认配置的覆盖行为，以部署的实际加载逻辑为准。

原 WDL 的全部输入均在 runner 中有对应映射：两个 reads 通过 `inputs` 声明，其余参数通过 `param_overrides` 声明。默认值优先取原 JSON；原 JSON 中未写出的参数沿用 WDL 默认值。字符串形式的 `diamond_evalue`、`mapper_min_coverage` 和数据库版本号保留字符串类型。

## 模块与 reads 路径

| 开关 | 模块 | 输入和默认行为 |
| --- | --- | --- |
| `do_qc` | Trimmomatic 质控 | 默认开启，按是否提供 R2 选择单端或双端质控 |
| `do_function` | DIAMOND blastx + eggNOG no_search | 默认开启，使用质控后的 reads；关闭质控时使用原 reads |
| `do_arg` | minimap2 / MEGARes | 默认开启，使用与功能模块相同的 reads 路径 |
| `do_vf` | minimap2 / VFDB-core | 默认开启，使用与功能模块相同的 reads 路径 |
| `do_mge_family` | DIAMOND blastx / mobileOG 家族分析 | 默认开启，使用与功能模块相同的 reads 路径；`mge_family_level` 沿用 `family` |
| `do_humann` | HUMAnN3 + MetaPhlAn | 默认关闭，启用时始终使用原始输入 reads |

这里的 ARG/VF 数据库参数虽然沿用 `abricate_*` 名称，原 read 模块实际使用的是对应的读段比对流程。包装不更换工具或修改分析逻辑。MGE 模块输出家族丰度，本 workflow 不执行 FuncAssembly 的基因组 MGE 识别或跨样本追踪。

## 输出

| WDL 输出键 | Agent 收集路径 | 要求 |
| --- | --- | --- |
| `FuncReads.config_yaml` | `data/output/config.yaml` | 必需，由 `WriteConfig` 生成 |
| `FuncReads.results_tar` | `data/output/results.tar.gz` | 必需，由原 `Collect` 任务生成 |
| `FuncReads.gene_annotations_tsv` | `data/output/gene_annotations.tsv` | 可选，`do_function=true` 时产生 |
| `FuncReads.annotation_terms_tsv` | `data/output/annotation_terms.tsv` | 可选，`do_function=true` 时产生 |
| `FuncReads.arg_hits_tsv` | `data/output/arg_hits.tsv` | 可选，`do_arg=true` 时产生 |
| `FuncReads.vf_hits_tsv` | `data/output/vf_hits.tsv` | 可选，`do_vf=true` 时产生 |
| `FuncReads.mge_family_tsv` | `data/output/mge_family_abundance.tsv` | 可选，`do_mge_family=true` 时产生 |
| `FuncReads.humann_genefamilies_tsv` | `data/output/humann_genefamilies.tsv` | 可选，`do_humann=true` 时产生 |
| `FuncReads.humann_pathabundance_tsv` | `data/output/humann_pathabundance.tsv` | 可选，`do_humann=true` 时产生 |
| `FuncReads.metaphlan_profile_tsv` | `data/output/metaphlan_profile.tsv` | 可选，`do_humann=true` 时产生 |

原 WDL 对八张模块结果表使用 `File?`，runner 对应设置 `required: false`，关闭模块时允许没有对应文件。

`Collect` 会将可用的清洗 reads、QC、注释表、JSONL 及 status 等传给镜像中的 `collect_outputs.sh`，再生成归档；归档内部布局以该脚本为准。原 WDL 的 `qc_reads_json` 是 `Array[File]`，关闭 QC 时为空数组，本包装保留原定义，不将它当作单个文件映射。QC 文件已传入原收集任务，亦可通过 Cromwell 的该数组输出查询。`sample` 是样本名字符串，不作为文件输出收集。

## 数据库、镜像和资源

原 JSON 中的 eggNOG、mobileOG 目录、mobileOG DIAMOND 数据库、metadata、ARG/VF 数据库与 metadata/manifest，以及 HUMAnN、MetaPhlAn 路径全部保留。这些数据库输入在 WDL 中是 `String` 路径，需要在对应任务容器中挂载并可读，不会作为 `File` 输入由 Cromwell 自动本地化。启用 HUMAnN 前需准备对应的数据库和镜像。

镜像沿用原配置：

- `docker_python`：`cncb/funcreads-python:v1`；
- `docker_trimmomatic`：`cncb/funcreads-trimmomatic:v1`；
- `docker_eggnog`：`cncb/funcreads-eggnog:v1`；
- `docker_align`：`cncb/funcreads-align:v1`；
- `docker_humann`：`cncb/funcreads-humann:v1`。

`pipeline_dir` 默认 `/opt/funcreads`，`scripts_dir` 默认 `/app/scripts`。相关镜像需包含流程代码、`generate_config.py`、`run_module.sh` 和 `collect_outputs.sh`，收集任务还使用 `tar`。

默认 `threads=8`、`disk_gb=300`。各任务仍使用原 WDL 的 CPU/内存配置：QC 为 8 CPU / 16 GB，功能和 MGE 家族任务各为 8 CPU / 64 GB，比对任务各为 8 CPU / 32 GB，HUMAnN 为 16 CPU / 64 GB。并行执行时总占用会高于单个任务。

## Agent 使用

注册名称为 `pipeline_name: funcreads`，目录名为 `metagenomic_functional_annotation`。将本目录放入 Agent 的 pipeline 目录，确认 Cromwell、镜像、数据库挂载和样本文件可用，再提交任务。直接提交 Cromwell 时也使用本目录的 `workflow.wdl`、`inputs.json` 和 `options.json`。
