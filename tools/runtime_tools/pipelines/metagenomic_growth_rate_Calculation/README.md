# Metagenomic growth rate calculation

这是 `StrainCoPTRV2` WDL 的 Agent 包装目录，适用于单端或双端宏基因组 FASTQ 的 CoPTR 生长速度分析。

## 输入

- `read1`：必填的 R1 FASTQ/FASTQ.GZ 文件；
- `read2`：可选的双端 R2 FASTQ/FASTQ.GZ 文件；
- `assembly_accession` 或 `assembly_fasta`：必须二选一。按物种名或 Taxid 查询 MSCAN，确认带版本号的组装登录号，或上传单个未压缩的参考基因组 FASTA。
- `sample_id`：样本名称，默认是 `SAMPLE`；
- `min_reads`、线程数和运行资源：由 runner 参数提供。

工作流不会执行接头去除、质量控制、宿主过滤或组装。需要这些步骤时，应先运行相应的上游 pipeline。

## 工作步骤和输出

工作流调用容器内的 `run_coptr_sample.sh`，根据是否提供 R2 选择单端或双端分析，使用 CoPTR 参考基因组和索引估计基因组的 replication rate。输出为：

- `coptr_log2ptr.csv`：genome × sample 的 log2(PTR) 结果表。

## Cromwell 部署要求

StrainCoPTRV2 使用 MSCAN 的单个参考组装构建索引。部署时请将 `runner.yaml` 中的 `assembly_dir` 设为 MSCAN 的 `cromwell.strain-coptr.coptr-ref-dir`，并确认 Cromwell 可以读取 `<accession>.fasta`。直接调用 WDL 时提供 `StrainCoPTRV2.assembly_fasta`。

## 文件说明

- `workflow.wdl`：MSCAN StrainCoPTRV2 工作流；
- `runner.yaml`：Agent 的 FASTQ 输入、CoPTR 参数和输出合同；
- `inputs.json`：镜像、样本名和资源默认值；
- `options.json`：Cromwell 输出选项。

结果依赖输入 reads、参考基因组、CoPTR 索引和最小 reads 阈值，属于分析结果，不等同于临床诊断。
