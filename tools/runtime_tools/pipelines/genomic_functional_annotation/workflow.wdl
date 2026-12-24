version 1.0

# =============================================================================
# FuncAssembly — Cromwell / WDL 版
#
# 对应 Python 流程 workflow.py 的逐样本模块：
#   Annotation (Bakta)
#     ├─ Function (eggNOG-mapper)     依赖蛋白 FASTA
#     ├─ Arg (ABRicate / MEGARes)     可选 GFF 基因上下文
#     └─ Vf  (ABRicate / VFDB-core)   可选 GFF 基因上下文
#   MgeIdentify (geNomad + ISEScan + IntegronFinder + CheckV)  与 Bakta 并行
#   对外收集四张主表：vf_hits / arg_hits / gene_annotations / mge_calls
#   以及 Bakta 环形图 annotation_svg（每个样本一张）
#   跨样本追踪是独立 workflow（funcassembly_tracking.wdl），只消费本流程的 mge_calls_tsv
#
# 科学参数全部来自 input.json；大库用 String 路径 + 卷挂载，勿 File 本地化。
#
# 构建（在 FuncAssembly/ 目录，实际走仓库根目录 images/）:
#   bash wdl/build_images.sh
# 工具镜像来自 quay.io/biocontainers；eggNOG / align 与 FuncReads 共用 tool 层。
#
# 提交:
#   java -jar cromwell.jar run wdl/funcassembly.wdl \
#     --inputs wdl/input.json \
#     --options wdl/options.json \
#     -Dconfig.file=wdl/cromwell.conf
# =============================================================================

workflow FuncAssembly {
  input {
    String sample_id
    File   genome_fasta

    Boolean do_annotation = true
    Boolean do_function = true
    Boolean do_arg = true
    Boolean do_vf = true
    Boolean do_mge_identify = true

    String db_bakta
    String db_eggnog
    String db_genomad
    String db_checkv
    String abricate_arg_datadir
    String abricate_arg_metadata
    String abricate_arg_manifest = ""
    String abricate_vf_datadir
    String abricate_vf_metadata
    String abricate_vf_manifest = ""

    Boolean bakta_complete = false
    String  bakta_gram = ""
    String  bakta_genus = ""
    String  bakta_species = ""
    Int     bakta_min_contig_length = 1
    Boolean bakta_skip_amr = false
    String  eggnog_search_mode = "diamond"

    Int    abricate_min_identity = 80
    Int    abricate_min_coverage = 60
    String abricate_arg_database_name = "megares_v3"
    String abricate_arg_database_version = "3.0"
    String abricate_vf_database_name = "vfdb_core"
    String abricate_vf_database_version = "core"

    Boolean genomad_enabled = true
    String  genomad_preset = "default"
    Boolean genomad_enable_score_calibration = false
    Int     genomad_splits = 1
    Boolean isescan_enabled = true
    Boolean isescan_remove_short_is = false
    Boolean integronfinder_enabled = true
    Boolean integronfinder_local_max = true
    Boolean integronfinder_func_annot = true
    Int     integronfinder_calin_threshold = 2
    Boolean checkv_enabled = true
    Int     colocalization_distance_bp = 500

    Int mash_kmer_size = 21
    Int mash_sketch_size = 2000
    Float max_mash_distance = 0.05
    Float min_length_ratio = 0.8
    String minimap2_preset = "asm10"
    Float mge_min_identity = 0.95
    Float mge_min_coverage = 0.80
    Int min_flank_length = 500
    Int min_informative_flanks = 2
    Float shared_context_min_similarity = 0.80
    Float transfer_context_max_similarity = 0.30
    Int flank_size = 5000

    Int threads = 8
    String pipeline_dir = "/opt/funcassembly"
    String scripts_dir = "/app/scripts"
    String docker_python = "cncb/funcassembly-python:v1"
    String docker_bakta = "cncb/funcassembly-bakta:v1"
    String docker_eggnog = "cncb/funcassembly-eggnog:v1"
    String docker_abricate = "cncb/funcassembly-abricate:v1"
    String docker_mge = "cncb/funcassembly-mge:v1"
    String docker_align = "cncb/funcassembly-align:v1"

    Int cpu_annotation = 8
    Int mem_annotation_gb = 64
    Int cpu_function = 8
    Int mem_function_gb = 64
    Int cpu_abricate = 8
    Int mem_abricate_gb = 16
    Int cpu_mge = 8
    Int mem_mge_gb = 64
    Int disk_gb = 200
  }

  Boolean run_function = do_function && do_annotation

  call WriteConfig {
    input:
      threads = threads,
      do_annotation = do_annotation,
      do_function = do_function,
      do_arg = do_arg,
      do_vf = do_vf,
      do_mge_identify = do_mge_identify,
      do_mge_tracking = false,
      db_bakta = db_bakta,
      db_eggnog = db_eggnog,
      db_genomad = db_genomad,
      db_checkv = db_checkv,
      abricate_arg_datadir = abricate_arg_datadir,
      abricate_arg_metadata = abricate_arg_metadata,
      abricate_arg_manifest = abricate_arg_manifest,
      abricate_vf_datadir = abricate_vf_datadir,
      abricate_vf_metadata = abricate_vf_metadata,
      abricate_vf_manifest = abricate_vf_manifest,
      bakta_complete = bakta_complete,
      bakta_gram = bakta_gram,
      bakta_genus = bakta_genus,
      bakta_species = bakta_species,
      bakta_min_contig_length = bakta_min_contig_length,
      bakta_skip_amr = bakta_skip_amr,
      eggnog_search_mode = eggnog_search_mode,
      abricate_min_identity = abricate_min_identity,
      abricate_min_coverage = abricate_min_coverage,
      abricate_arg_database_name = abricate_arg_database_name,
      abricate_arg_database_version = abricate_arg_database_version,
      abricate_vf_database_name = abricate_vf_database_name,
      abricate_vf_database_version = abricate_vf_database_version,
      genomad_enabled = genomad_enabled,
      genomad_preset = genomad_preset,
      genomad_enable_score_calibration = genomad_enable_score_calibration,
      genomad_splits = genomad_splits,
      isescan_enabled = isescan_enabled,
      isescan_remove_short_is = isescan_remove_short_is,
      integronfinder_enabled = integronfinder_enabled,
      integronfinder_local_max = integronfinder_local_max,
      integronfinder_func_annot = integronfinder_func_annot,
      integronfinder_calin_threshold = integronfinder_calin_threshold,
      checkv_enabled = checkv_enabled,
      colocalization_distance_bp = colocalization_distance_bp,
      mash_kmer_size = mash_kmer_size,
      mash_sketch_size = mash_sketch_size,
      max_mash_distance = max_mash_distance,
      min_length_ratio = min_length_ratio,
      minimap2_preset = minimap2_preset,
      mge_min_identity = mge_min_identity,
      mge_min_coverage = mge_min_coverage,
      min_flank_length = min_flank_length,
      min_informative_flanks = min_informative_flanks,
      shared_context_min_similarity = shared_context_min_similarity,
      transfer_context_max_similarity = transfer_context_max_similarity,
      flank_size = flank_size,
      scripts_dir = scripts_dir,
      docker_image = docker_python
  }

  if (do_annotation) {
    call Annotation {
      input:
        sample_id = sample_id,
        genome_fasta = genome_fasta,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_bakta,
        cpu = cpu_annotation,
        memory_gb = mem_annotation_gb,
        disk_gb = disk_gb
    }
  }

  if (run_function) {
    call Function {
      input:
        sample_id = sample_id,
        genome_fasta = genome_fasta,
        annotation_faa = select_first([Annotation.faa]),
        annotation_tar = Annotation.annotation_tar,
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
        genome_fasta = genome_fasta,
        annotation_gff3 = Annotation.gff3,
        annotation_tar = Annotation.annotation_tar,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_abricate,
        cpu = cpu_abricate,
        memory_gb = mem_abricate_gb,
        disk_gb = disk_gb
    }
  }

  if (do_vf) {
    call Vf {
      input:
        sample_id = sample_id,
        genome_fasta = genome_fasta,
        annotation_gff3 = Annotation.gff3,
        annotation_tar = Annotation.annotation_tar,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_abricate,
        cpu = cpu_abricate,
        memory_gb = mem_abricate_gb,
        disk_gb = disk_gb
    }
  }

  if (do_mge_identify) {
    call MgeIdentify {
      input:
        sample_id = sample_id,
        genome_fasta = genome_fasta,
        config_yaml = WriteConfig.config_yaml,
        threads = threads,
        pipeline_dir = pipeline_dir,
        scripts_dir = scripts_dir,
        docker_image = docker_mge,
        cpu = cpu_mge,
        memory_gb = mem_mge_gb,
        disk_gb = disk_gb
    }
  }

  output {
    File? vf_hits_tsv            = Vf.hits
    File? arg_hits_tsv           = Arg.hits
    File? gene_annotations_tsv   = Function.gene_annotations
    File? mge_calls_tsv          = MgeIdentify.all_mge_calls
    File? annotation_svg         = Annotation.svg
  }
}


task WriteConfig {
  input {
    Int     threads
    Boolean do_annotation
    Boolean do_function
    Boolean do_arg
    Boolean do_vf
    Boolean do_mge_identify
    Boolean do_mge_tracking = false
    String  db_bakta
    String  db_eggnog
    String  db_genomad
    String  db_checkv
    String  abricate_arg_datadir
    String  abricate_arg_metadata
    String  abricate_arg_manifest
    String  abricate_vf_datadir
    String  abricate_vf_metadata
    String  abricate_vf_manifest
    Boolean bakta_complete
    String  bakta_gram
    String  bakta_genus
    String  bakta_species
    Int     bakta_min_contig_length
    Boolean bakta_skip_amr = false
    String  eggnog_search_mode
    Int     abricate_min_identity
    Int     abricate_min_coverage
    String  abricate_arg_database_name
    String  abricate_arg_database_version
    String  abricate_vf_database_name
    String  abricate_vf_database_version
    Boolean genomad_enabled
    String  genomad_preset
    Boolean genomad_enable_score_calibration
    Int     genomad_splits
    Boolean isescan_enabled
    Boolean isescan_remove_short_is
    Boolean integronfinder_enabled
    Boolean integronfinder_local_max
    Boolean integronfinder_func_annot
    Int     integronfinder_calin_threshold
    Boolean checkv_enabled
    Int     colocalization_distance_bp
    Int     mash_kmer_size
    Int     mash_sketch_size
    Float   max_mash_distance
    Float   min_length_ratio
    String  minimap2_preset
    Float   mge_min_identity
    Float   mge_min_coverage
    Int     min_flank_length
    Int     min_informative_flanks
    Float   shared_context_min_similarity
    Float   transfer_context_max_similarity
    Int     flank_size
    String  scripts_dir
    String  docker_image
  }

  command <<<
    set -euo pipefail
    python3 "~{scripts_dir}/generate_config.py" \
      --out config.yaml \
      --threads ~{threads} \
      --enable-annotation "~{do_annotation}" \
      --enable-function "~{do_function}" \
      --enable-arg "~{do_arg}" \
      --enable-vf "~{do_vf}" \
      --enable-mge-identify "~{do_mge_identify}" \
      --enable-mge-tracking "~{do_mge_tracking}" \
      --db-bakta "~{db_bakta}" \
      --db-eggnog "~{db_eggnog}" \
      --db-genomad "~{db_genomad}" \
      --db-checkv "~{db_checkv}" \
      --abricate-arg-datadir "~{abricate_arg_datadir}" \
      --abricate-arg-metadata "~{abricate_arg_metadata}" \
      --abricate-arg-manifest "~{abricate_arg_manifest}" \
      --abricate-vf-datadir "~{abricate_vf_datadir}" \
      --abricate-vf-metadata "~{abricate_vf_metadata}" \
      --abricate-vf-manifest "~{abricate_vf_manifest}" \
      --bakta-complete "~{bakta_complete}" \
      --bakta-gram "~{bakta_gram}" \
      --bakta-genus "~{bakta_genus}" \
      --bakta-species "~{bakta_species}" \
      --bakta-min-contig-length ~{bakta_min_contig_length} \
      --bakta-skip-amr "~{bakta_skip_amr}" \
      --eggnog-search-mode "~{eggnog_search_mode}" \
      --abricate-min-identity ~{abricate_min_identity} \
      --abricate-min-coverage ~{abricate_min_coverage} \
      --abricate-arg-database-name "~{abricate_arg_database_name}" \
      --abricate-arg-database-version "~{abricate_arg_database_version}" \
      --abricate-vf-database-name "~{abricate_vf_database_name}" \
      --abricate-vf-database-version "~{abricate_vf_database_version}" \
      --genomad-enabled "~{genomad_enabled}" \
      --genomad-preset "~{genomad_preset}" \
      --genomad-enable-score-calibration "~{genomad_enable_score_calibration}" \
      --genomad-splits ~{genomad_splits} \
      --isescan-enabled "~{isescan_enabled}" \
      --isescan-remove-short-is "~{isescan_remove_short_is}" \
      --integronfinder-enabled "~{integronfinder_enabled}" \
      --integronfinder-local-max "~{integronfinder_local_max}" \
      --integronfinder-func-annot "~{integronfinder_func_annot}" \
      --integronfinder-calin-threshold ~{integronfinder_calin_threshold} \
      --checkv-enabled "~{checkv_enabled}" \
      --colocalization-distance-bp ~{colocalization_distance_bp} \
      --mash-kmer-size ~{mash_kmer_size} \
      --mash-sketch-size ~{mash_sketch_size} \
      --max-mash-distance ~{max_mash_distance} \
      --min-length-ratio ~{min_length_ratio} \
      --minimap2-preset "~{minimap2_preset}" \
      --mge-min-identity ~{mge_min_identity} \
      --mge-min-coverage ~{mge_min_coverage} \
      --min-flank-length ~{min_flank_length} \
      --min-informative-flanks ~{min_informative_flanks} \
      --shared-context-min-similarity ~{shared_context_min_similarity} \
      --transfer-context-max-similarity ~{transfer_context_max_similarity} \
      --flank-size ~{flank_size}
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


task Annotation {
  input {
    String sample_id
    File   genome_fasta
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
      --module annotation \
      --sample "~{sample_id}" \
      --input "~{genome_fasta}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads}
  >>>

  output {
    File gff3 = "outputs/~{sample_id}.gff3"
    File faa = "outputs/~{sample_id}.faa"
    File annotation_tar = "outputs/annotation.tar.gz"
    # Bakta normally writes this circular plot, but can legitimately omit it
    # for inputs it cannot plot.  Do not turn a successful annotation into a
    # Cromwell output-collection failure in that case.
    File? svg = "outputs/~{sample_id}.svg"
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
    File   genome_fasta
    File   annotation_faa
    File?  annotation_tar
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
    if [ -n "~{annotation_tar}" ] && [ -f "~{annotation_tar}" ]; then
      EXTRA+=(--annotation-tar "~{annotation_tar}")
    fi
    bash "~{scripts_dir}/run_module.sh" \
      --module function \
      --sample "~{sample_id}" \
      --input "~{genome_fasta}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      --annotation-faa "~{annotation_faa}" \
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
    File   genome_fasta
    File?  annotation_gff3
    File?  annotation_tar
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
    if [ -n "~{annotation_gff3}" ] && [ -f "~{annotation_gff3}" ]; then
      EXTRA+=(--annotation-gff3 "~{annotation_gff3}")
    fi
    if [ -n "~{annotation_tar}" ] && [ -f "~{annotation_tar}" ]; then
      EXTRA+=(--annotation-tar "~{annotation_tar}")
    fi
    bash "~{scripts_dir}/run_module.sh" \
      --module arg \
      --sample "~{sample_id}" \
      --input "~{genome_fasta}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File hits = "outputs/arg_hits.tsv"
    File hits_jsonl = "outputs/arg_hits.jsonl"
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
    File   genome_fasta
    File?  annotation_gff3
    File?  annotation_tar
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
    if [ -n "~{annotation_gff3}" ] && [ -f "~{annotation_gff3}" ]; then
      EXTRA+=(--annotation-gff3 "~{annotation_gff3}")
    fi
    if [ -n "~{annotation_tar}" ] && [ -f "~{annotation_tar}" ]; then
      EXTRA+=(--annotation-tar "~{annotation_tar}")
    fi
    bash "~{scripts_dir}/run_module.sh" \
      --module vf \
      --sample "~{sample_id}" \
      --input "~{genome_fasta}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File hits = "outputs/vf_hits.tsv"
    File hits_jsonl = "outputs/vf_hits.jsonl"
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


task MgeIdentify {
  input {
    String sample_id
    File   genome_fasta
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
      --module mge_identify \
      --sample "~{sample_id}" \
      --input "~{genome_fasta}" \
      --out-dir work \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --threads ~{threads}
  >>>

  output {
    File all_mge_calls = "outputs/all_mge_calls.tsv"
    File mge_tar = "outputs/mge.tar.gz"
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


task MgeTracking {
  input {
    Array[String] sample_ids
    Array[File]   genome_fastas
    Array[File]   mge_calls
    File          config_yaml
    File?         user_list
    Int           threads
    String        pipeline_dir
    String        scripts_dir
    String        docker_image
    Int           cpu
    Int           memory_gb
    Int           disk_gb
  }

  command <<<
    set -euo pipefail
    EXTRA=()
    if [ -n "~{user_list}" ] && [ -f "~{user_list}" ]; then
      EXTRA+=(--user-list "~{user_list}")
    fi
    bash "~{scripts_dir}/run_tracking.sh" \
      --config "~{config_yaml}" \
      --pipeline-dir "~{pipeline_dir}" \
      --out-dir work \
      --sample-ids "~{sep=',' sample_ids}" \
      --fastas "~{sep=',' genome_fastas}" \
      --mge-calls "~{sep=',' mge_calls}" \
      --threads ~{threads} \
      "${EXTRA[@]}"
  >>>

  output {
    File pairwise_tracking = "outputs/pairwise_tracking.tsv"
    File mgetracking_list = "outputs/mgetracking_list.tsv"
    File transfer_events = "outputs/transfer_events.tsv"
    File presence_matrix = "outputs/presence_matrix.tsv"
    File tracking_tar = "outputs/mge_tracking.tar.gz"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}
