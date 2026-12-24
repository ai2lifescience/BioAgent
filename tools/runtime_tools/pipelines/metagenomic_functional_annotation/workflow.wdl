version 1.0

# =============================================================================
# FuncReads — Cromwell / WDL 版
#
# 对应 Python 流程 workflow.py 的逐样本模块：
#   Qc (Trimmomatic)
#     ├─ Function (DIAMOND blastx + eggNOG no_search)   用清洗后 reads
#     ├─ Arg (minimap2 / MEGARes)
#     ├─ Vf  (minimap2 / VFDB-core)
#     └─ MgeFamily (DIAMOND blastx / mobileOG)
#   Humann (HUMAnN3 + MetaPhlAn)  用原始 reads，默认关
#   Collect  收成与 workflow.py 单样本契约一致的目录
#
# 科学参数全部来自 input.json；大库用 String 路径 + 卷挂载，勿 File 本地化。
#
# 构建（在 FuncReads/ 目录，实际走仓库根目录 images/）:
#   bash wdl/build_images.sh
# eggNOG / align 与 FuncAssembly 共用 cncb/tool-eggnog、cncb/tool-align。
#
# 提交:
#   java -jar cromwell.jar run wdl/funcreads.wdl \
#     --inputs wdl/input.json \
#     --options wdl/options.json \
#     -Dconfig.file=wdl/cromwell.conf
# =============================================================================

workflow FuncReads {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2

    Boolean do_qc = true
    Boolean do_function = true
    Boolean do_arg = true
    Boolean do_vf = true
    Boolean do_mge_family = true
    Boolean do_humann = false
    String  mge_family_level = "family"

    String db_eggnog
    String db_mobileog
    String db_mobileog_dmnd
    String db_mobileog_metadata
    String mobileog_field_accession = "mobileOG Entry Name"
    String mobileog_field_major = "Major mobileOG Category"
    String mobileog_field_minor = "Minor mobileOG Categories"
    String mobileog_field_function = "Manual Annotation"
    String abricate_arg_datadir
    String abricate_arg_metadata
    String abricate_vf_datadir
    String abricate_vf_metadata
    String abricate_vf_manifest = ""
    String db_humann = ""
    String db_metaphlan = ""

    String trimmomatic_xmx = "-Xmx8G"
    String trimmomatic_options = "LEADING:3,TRAILING:3,SLIDINGWINDOW:4:15,MINLEN:36"
    String diamond_evalue = "1.0e-5"
    Int    diamond_min_identity = 30
    Int    diamond_min_query_coverage = 60
    String diamond_options = "--sensitive"
    String minimap2_options = "-x,sr,--secondary=no"
    Int    mapper_min_identity = 80
    String mapper_min_coverage = "0"
    Int    mapper_min_mapq = 10
    Int    mapper_min_alignment_length = 30
    Int    mapper_min_supporting_reads = 2
    String abricate_arg_database_name = "megares_v3"
    String abricate_arg_database_version = "3.0"
    String abricate_vf_database_name = "vfdb_core"
    String abricate_vf_database_version = "core"

    Int threads = 8
    String pipeline_dir = "/opt/funcreads"
    String scripts_dir = "/app/scripts"
    String docker_python = "cncb/funcreads-python:v1"
    String docker_trimmomatic = "cncb/funcreads-trimmomatic:v1"
    String docker_eggnog = "cncb/funcreads-eggnog:v1"
    String docker_align = "cncb/funcreads-align:v1"
    String docker_humann = "cncb/funcreads-humann:v1"

    Int cpu_qc = 8
    Int mem_qc_gb = 16
    Int cpu_function = 8
    Int mem_function_gb = 64
    Int cpu_map = 8
    Int mem_map_gb = 32
    Int cpu_humann = 16
    Int mem_humann_gb = 64
    Int disk_gb = 300
  }

  Boolean paired = defined(fastq_r2)

  call WriteConfig {
    input:
      threads = threads,
      do_qc = do_qc,
      do_function = do_function,
      do_arg = do_arg,
      do_vf = do_vf,
      do_mge_family = do_mge_family,
      do_humann = do_humann,
      mge_family_level = mge_family_level,
      db_eggnog = db_eggnog,
      db_mobileog = db_mobileog,
      db_mobileog_dmnd = db_mobileog_dmnd,
      db_mobileog_metadata = db_mobileog_metadata,
      mobileog_field_accession = mobileog_field_accession,
      mobileog_field_major = mobileog_field_major,
      mobileog_field_minor = mobileog_field_minor,
      mobileog_field_function = mobileog_field_function,
      abricate_arg_datadir = abricate_arg_datadir,
      abricate_arg_metadata = abricate_arg_metadata,
      abricate_vf_datadir = abricate_vf_datadir,
      abricate_vf_metadata = abricate_vf_metadata,
      abricate_vf_manifest = abricate_vf_manifest,
      db_humann = db_humann,
      db_metaphlan = db_metaphlan,
      trimmomatic_xmx = trimmomatic_xmx,
      trimmomatic_options = trimmomatic_options,
      diamond_evalue = diamond_evalue,
      diamond_min_identity = diamond_min_identity,
      diamond_min_query_coverage = diamond_min_query_coverage,
      diamond_options = diamond_options,
      minimap2_options = minimap2_options,
      mapper_min_identity = mapper_min_identity,
      mapper_min_coverage = mapper_min_coverage,
      mapper_min_mapq = mapper_min_mapq,
      mapper_min_alignment_length = mapper_min_alignment_length,
      mapper_min_supporting_reads = mapper_min_supporting_reads,
      abricate_arg_database_name = abricate_arg_database_name,
      abricate_arg_database_version = abricate_arg_database_version,
      abricate_vf_database_name = abricate_vf_database_name,
      abricate_vf_database_version = abricate_vf_database_version,
      scripts_dir = scripts_dir,
      docker_image = docker_python
  }

  if (do_qc && paired) {
    call QcPe {
      input:
        sample_id = sample_id,
        fastq_r1 = fastq_r1,
        fastq_r2 = select_first([fastq_r2]),
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_trimmomatic,
        cpu = cpu_qc,
        memory_gb = mem_qc_gb,
        disk_gb = disk_gb
    }
  }

  if (do_qc && !paired) {
    call QcSe {
      input:
        sample_id = sample_id,
        fastq_r1 = fastq_r1,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_trimmomatic,
        cpu = cpu_qc,
        memory_gb = mem_qc_gb,
        disk_gb = disk_gb
    }
  }

  File reads_r1 = select_first([QcPe.cleaned_r1, QcSe.cleaned_r1, fastq_r1])
  File? reads_r2 = if paired then select_first([QcPe.cleaned_r2, fastq_r2]) else fastq_r2

  if (do_function) {
    call Function {
      input:
        sample_id = sample_id,
        fastq_r1 = reads_r1,
        fastq_r2 = reads_r2,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_eggnog,
        cpu = cpu_function,
        memory_gb = mem_function_gb,
        disk_gb = disk_gb
    }
  }

  if (do_arg) {
    call Arg {
      input:
        sample_id = sample_id,
        fastq_r1 = reads_r1,
        fastq_r2 = reads_r2,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_align,
        cpu = cpu_map,
        memory_gb = mem_map_gb,
        disk_gb = disk_gb
    }
  }

  if (do_vf) {
    call Vf {
      input:
        sample_id = sample_id,
        fastq_r1 = reads_r1,
        fastq_r2 = reads_r2,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_align,
        cpu = cpu_map,
        memory_gb = mem_map_gb,
        disk_gb = disk_gb
    }
  }

  if (do_mge_family) {
    call MgeFamily {
      input:
        sample_id = sample_id,
        fastq_r1 = reads_r1,
        fastq_r2 = reads_r2,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        mge_family_level = mge_family_level,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_eggnog,
        cpu = cpu_function,
        memory_gb = mem_function_gb,
        disk_gb = disk_gb
    }
  }

  if (do_humann) {
    call Humann {
      input:
        sample_id = sample_id,
        fastq_r1 = fastq_r1,
        fastq_r2 = fastq_r2,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_humann,
        cpu = cpu_humann,
        memory_gb = mem_humann_gb,
        disk_gb = disk_gb
    }
  }

  if (do_qc) {
    File cleaned_r1_collect = select_first([QcPe.cleaned_r1, QcSe.cleaned_r1])
  }

  call Collect {
    input:
      sample_id = sample_id,
      qc_reads = select_first([QcPe.qc_reads, QcSe.qc_reads, WriteConfig.qc_placeholder]),
      cleaned_r1 = cleaned_r1_collect,
      cleaned_r2 = QcPe.cleaned_r2,
      gene_annotations = Function.gene_annotations,
      annotation_terms = Function.annotation_terms,
      arg_hits = Arg.arg_hits,
      arg_jsonl = Arg.arg_jsonl,
      vf_hits = Vf.vf_hits,
      vf_jsonl = Vf.vf_jsonl,
      mge_family = MgeFamily.mge_family,
      humann_genefamilies = Humann.humann_genefamilies,
      humann_pathabundance = Humann.humann_pathabundance,
      metaphlan_profile = Humann.metaphlan_profile,
      status_json = select_first([Humann.status, MgeFamily.status, Vf.status, Arg.status, Function.status, QcPe.status, QcSe.status, WriteConfig.status_placeholder]),
      qc_json = select_first([Humann.qc, MgeFamily.qc, Vf.qc, Arg.qc, Function.qc, QcPe.qc, QcSe.qc, WriteConfig.qc_placeholder]),
      scripts_dir = scripts_dir,
      docker_image = docker_python,
      disk_gb = disk_gb
  }

  output {
    File  config_yaml              = WriteConfig.config_yaml
    File  results_tar              = Collect.results_tar
    Array[File] qc_reads_json      = select_all([QcPe.qc_reads, QcSe.qc_reads])
    File? gene_annotations_tsv     = Function.gene_annotations
    File? annotation_terms_tsv     = Function.annotation_terms
    File? arg_hits_tsv             = Arg.arg_hits
    File? vf_hits_tsv              = Vf.vf_hits
    File? mge_family_tsv           = MgeFamily.mge_family
    File? humann_genefamilies_tsv  = Humann.humann_genefamilies
    File? humann_pathabundance_tsv = Humann.humann_pathabundance
    File? metaphlan_profile_tsv    = Humann.metaphlan_profile
    String sample                  = sample_id
  }
}


task WriteConfig {
  input {
    Int     threads
    Boolean do_qc
    Boolean do_function
    Boolean do_arg
    Boolean do_vf
    Boolean do_mge_family
    Boolean do_humann
    String  mge_family_level
    String  db_eggnog
    String  db_mobileog
    String  db_mobileog_dmnd
    String  db_mobileog_metadata
    String  mobileog_field_accession
    String  mobileog_field_major
    String  mobileog_field_minor
    String  mobileog_field_function
    String  abricate_arg_datadir
    String  abricate_arg_metadata
    String  abricate_vf_datadir
    String  abricate_vf_metadata
    String  abricate_vf_manifest
    String  db_humann
    String  db_metaphlan
    String  trimmomatic_xmx
    String  trimmomatic_options
    String  diamond_evalue
    Int     diamond_min_identity
    Int     diamond_min_query_coverage
    String  diamond_options
    String  minimap2_options
    Int     mapper_min_identity
    String  mapper_min_coverage
    Int     mapper_min_mapq
    Int     mapper_min_alignment_length
    Int     mapper_min_supporting_reads
    String  abricate_arg_database_name
    String  abricate_arg_database_version
    String  abricate_vf_database_name
    String  abricate_vf_database_version
    String  scripts_dir
    String  docker_image
  }

  command <<<
    set -euo pipefail
    python3 "~{scripts_dir}/generate_config.py" \
      --out config.yaml \
      --threads ~{threads} \
      --enable-qc "~{do_qc}" \
      --enable-function "~{do_function}" \
      --enable-arg "~{do_arg}" \
      --enable-vf "~{do_vf}" \
      --enable-mge-family "~{do_mge_family}" \
      --enable-humann "~{do_humann}" \
      --mge-family-level "~{mge_family_level}" \
      --db-eggnog "~{db_eggnog}" \
      --db-mobileog "~{db_mobileog}" \
      --db-mobileog-dmnd "~{db_mobileog_dmnd}" \
      --db-mobileog-metadata "~{db_mobileog_metadata}" \
      --mobileog-field-accession "~{mobileog_field_accession}" \
      --mobileog-field-major "~{mobileog_field_major}" \
      --mobileog-field-minor "~{mobileog_field_minor}" \
      --mobileog-field-function "~{mobileog_field_function}" \
      --abricate-arg-datadir "~{abricate_arg_datadir}" \
      --abricate-arg-metadata "~{abricate_arg_metadata}" \
      --abricate-vf-datadir "~{abricate_vf_datadir}" \
      --abricate-vf-metadata "~{abricate_vf_metadata}" \
      --abricate-vf-manifest "~{abricate_vf_manifest}" \
      --db-humann "~{db_humann}" \
      --db-metaphlan "~{db_metaphlan}" \
      --trimmomatic-xmx="~{trimmomatic_xmx}" \
      --trimmomatic-options="~{trimmomatic_options}" \
      --diamond-evalue="~{diamond_evalue}" \
      --diamond-min-identity ~{diamond_min_identity} \
      --diamond-min-query-coverage ~{diamond_min_query_coverage} \
      --diamond-options="~{diamond_options}" \
      --minimap2-options="~{minimap2_options}" \
      --mapper-min-identity ~{mapper_min_identity} \
      --mapper-min-coverage "~{mapper_min_coverage}" \
      --mapper-min-mapq ~{mapper_min_mapq} \
      --mapper-min-alignment-length ~{mapper_min_alignment_length} \
      --mapper-min-supporting-reads ~{mapper_min_supporting_reads} \
      --abricate-arg-database-name "~{abricate_arg_database_name}" \
      --abricate-arg-database-version "~{abricate_arg_database_version}" \
      --abricate-vf-database-name "~{abricate_vf_database_name}" \
      --abricate-vf-database-version "~{abricate_vf_database_version}"
    printf '{"schema_version":"1.1","status":"config_ready"}\n' > status_placeholder.json
    printf '{"schema_version":"1.1","modules":{},"warnings":["no analysis module produced qc.json"]}\n' > qc_placeholder.json
  >>>

  output {
    File config_yaml = "config.yaml"
    File status_placeholder = "status_placeholder.json"
    File qc_placeholder = "qc_placeholder.json"
  }

  runtime {
    docker: docker_image
    cpu: 1
    memory: "2 GB"
    disks: "local-disk 10 SSD"
  }
}


task QcSe {
  input {
    String sample_id
    File   fastq_r1
    File   config_yaml
    Int    threads
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    bash "~{scripts_dir}/run_module.sh" \
      --module qc \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads}
  >>>

  output {
    File cleaned_r1 = "outputs/cleaned_R1.fastq.gz"
    File qc_reads = "outputs/qc_reads.json"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task QcPe {
  input {
    String sample_id
    File   fastq_r1
    File   fastq_r2
    File   config_yaml
    Int    threads
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    bash "~{scripts_dir}/run_module.sh" \
      --module qc \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --r2 "~{fastq_r2}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads}
  >>>

  output {
    File cleaned_r1 = "outputs/cleaned_R1.fastq.gz"
    File cleaned_r2 = "outputs/cleaned_R2.fastq.gz"
    File qc_reads = "outputs/qc_reads.json"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task Function {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2
    File   config_yaml
    Int    threads
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{fastq_r2}" ] && [ -f "~{fastq_r2}" ]; then EXTRA+=(--r2 "~{fastq_r2}"); fi
    bash "~{scripts_dir}/run_module.sh" \
      --module function \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File gene_annotations = "outputs/gene_annotations.tsv"
    File annotation_terms = "outputs/annotation_terms.tsv"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task Arg {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2
    File   config_yaml
    Int    threads
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{fastq_r2}" ] && [ -f "~{fastq_r2}" ]; then EXTRA+=(--r2 "~{fastq_r2}"); fi
    bash "~{scripts_dir}/run_module.sh" \
      --module arg \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File arg_hits = "outputs/arg_hits.tsv"
    File arg_jsonl = "outputs/arg_hits.jsonl"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task Vf {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2
    File   config_yaml
    Int    threads
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{fastq_r2}" ] && [ -f "~{fastq_r2}" ]; then EXTRA+=(--r2 "~{fastq_r2}"); fi
    bash "~{scripts_dir}/run_module.sh" \
      --module vf \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File vf_hits = "outputs/vf_hits.tsv"
    File vf_jsonl = "outputs/vf_hits.jsonl"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task MgeFamily {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2
    File   config_yaml
    Int    threads
    String mge_family_level
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{fastq_r2}" ] && [ -f "~{fastq_r2}" ]; then EXTRA+=(--r2 "~{fastq_r2}"); fi
    bash "~{scripts_dir}/run_module.sh" \
      --module mge_family \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      --mge-family-level "~{mge_family_level}" \
      "${EXTRA[@]}"
  >>>

  output {
    File mge_family = "outputs/mge_family_abundance.tsv"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task Humann {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2
    File   config_yaml
    Int    threads
    String pipeline_dir
    String scripts_dir
    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{fastq_r2}" ] && [ -f "~{fastq_r2}" ]; then EXTRA+=(--r2 "~{fastq_r2}"); fi
    bash "~{scripts_dir}/run_module.sh" \
      --module humann \
      --sample "~{sample_id}" \
      --r1 "~{fastq_r1}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File humann_genefamilies = "outputs/humann_genefamilies.tsv"
    File humann_pathabundance = "outputs/humann_pathabundance.tsv"
    File metaphlan_profile = "outputs/metaphlan_profile.tsv"
    File status = "outputs/status.json"
    File qc = "outputs/qc.json"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}


task Collect {
  input {
    String sample_id
    File?  qc_reads
    File?  cleaned_r1
    File?  cleaned_r2
    File?  gene_annotations
    File?  annotation_terms
    File?  arg_hits
    File?  arg_jsonl
    File?  vf_hits
    File?  vf_jsonl
    File?  mge_family
    File?  humann_genefamilies
    File?  humann_pathabundance
    File?  metaphlan_profile
    File?  status_json
    File?  qc_json
    File?  manifest_json
    String scripts_dir
    String docker_image
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{qc_reads}" ] && [ -f "~{qc_reads}" ]; then EXTRA+=(--qc-reads "~{qc_reads}"); fi
    if [ -n "~{cleaned_r1}" ] && [ -f "~{cleaned_r1}" ]; then EXTRA+=(--cleaned-r1 "~{cleaned_r1}"); fi
    if [ -n "~{cleaned_r2}" ] && [ -f "~{cleaned_r2}" ]; then EXTRA+=(--cleaned-r2 "~{cleaned_r2}"); fi
    if [ -n "~{gene_annotations}" ] && [ -f "~{gene_annotations}" ]; then EXTRA+=(--gene-annotations "~{gene_annotations}"); fi
    if [ -n "~{annotation_terms}" ] && [ -f "~{annotation_terms}" ]; then EXTRA+=(--annotation-terms "~{annotation_terms}"); fi
    if [ -n "~{arg_hits}" ] && [ -f "~{arg_hits}" ]; then EXTRA+=(--arg-hits "~{arg_hits}"); fi
    if [ -n "~{arg_jsonl}" ] && [ -f "~{arg_jsonl}" ]; then EXTRA+=(--arg-jsonl "~{arg_jsonl}"); fi
    if [ -n "~{vf_hits}" ] && [ -f "~{vf_hits}" ]; then EXTRA+=(--vf-hits "~{vf_hits}"); fi
    if [ -n "~{vf_jsonl}" ] && [ -f "~{vf_jsonl}" ]; then EXTRA+=(--vf-jsonl "~{vf_jsonl}"); fi
    if [ -n "~{mge_family}" ] && [ -f "~{mge_family}" ]; then EXTRA+=(--mge-family "~{mge_family}"); fi
    if [ -n "~{humann_genefamilies}" ] && [ -f "~{humann_genefamilies}" ]; then EXTRA+=(--humann-genefamilies "~{humann_genefamilies}"); fi
    if [ -n "~{humann_pathabundance}" ] && [ -f "~{humann_pathabundance}" ]; then EXTRA+=(--humann-pathabundance "~{humann_pathabundance}"); fi
    if [ -n "~{metaphlan_profile}" ] && [ -f "~{metaphlan_profile}" ]; then EXTRA+=(--metaphlan-profile "~{metaphlan_profile}"); fi
    if [ -n "~{status_json}" ] && [ -f "~{status_json}" ]; then EXTRA+=(--status "~{status_json}"); fi
    if [ -n "~{qc_json}" ] && [ -f "~{qc_json}" ]; then EXTRA+=(--qc "~{qc_json}"); fi
    if [ -n "~{manifest_json}" ] && [ -f "~{manifest_json}" ]; then EXTRA+=(--manifest "~{manifest_json}"); fi

    bash "~{scripts_dir}/collect_outputs.sh" "~{sample_id}" bundle "${EXTRA[@]}"
    tar -czf results.tar.gz -C bundle .
  >>>

  output {
    File results_tar = "results.tar.gz"
  }

  runtime {
    docker: docker_image
    cpu: 1
    memory: "4 GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}
