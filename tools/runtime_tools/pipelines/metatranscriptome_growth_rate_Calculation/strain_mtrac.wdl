version 1.0

workflow StrainMTRAcV2 {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    File? mgs_input

    # 按 assembly 选择的单个参考基因组 FASTA；mTRAc 数据库由 WDL 内部任务创建。
    File assembly_fasta

    Array[File] extra_mgs = []
    Int min_markers = 127
    Int threads = 16
    String docker_image = "cncb/strain-mtrac:v2.0"
    Int cpu = 16
    Int memory_gb = 64
    Int disk_gb = 200
  }

  call BuildMTRAcDatabase {
    input:
      assembly_fasta = assembly_fasta,
      min_markers = min_markers,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }

  call MTRAcSampleV2 {
    input:
      sample_id = sample_id,
      fastq_r1 = fastq_r1,
      fastq_r2 = fastq_r2,
      mgs_input = mgs_input,
      mtrac_database_files = BuildMTRAcDatabase.database_files,
      extra_mgs = extra_mgs,
      threads = threads,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }

  output {
    File growth_csv = MTRAcSampleV2.growth_csv
  }
}

task BuildMTRAcDatabase {
  input {
    File assembly_fasta
    Int min_markers
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    DB_NAME="assembly_db"
    DB_ROOT="$(pwd)/mtrac_databases"
    DB_DIR="${DB_ROOT}/${DB_NAME}"
    ASSEMBLY_FASTA="$(readlink -f "~{assembly_fasta}")"
    mkdir -p "${DB_ROOT}"

    # 只保留 extract/predict 需要的 hmm 与 models，避免把镜像自带的 EAM/Ecoli 等库拷进来。
    [[ -d /opt/mtrac/databases/hmm && -d /opt/mtrac/databases/models ]] || {
      echo "[ERROR] 镜像缺少 /opt/mtrac/databases/{hmm,models}" >&2
      exit 1
    }
    cp -a /opt/mtrac/databases/hmm /opt/mtrac/databases/models "${DB_ROOT}/"
    rm -rf /opt/mtrac/databases
    ln -s "${DB_ROOT}" /opt/mtrac/databases

    cd /opt/mtrac
    python mtrac.py extract -f "${ASSEMBLY_FASTA}" -db "${DB_NAME}"
    [[ -d "${DB_DIR}" ]] || {
      echo "[ERROR] mTRAc extract 未生成数据库目录: ${DB_DIR}" >&2
      exit 1
    }

    MAP_FILE="${DB_DIR}/${DB_NAME}.map"
    [[ -f "${MAP_FILE}" ]] || {
      echo "[ERROR] mTRAc extract 未生成 marker map: ${MAP_FILE}" >&2
      exit 1
    }
    awk -v db="${DB_NAME}" 'BEGIN{FS=OFS="\t"} NF>=3{$1=db} {print}' \
      "${MAP_FILE}" > "${MAP_FILE}.tmp"
    mv "${MAP_FILE}.tmp" "${MAP_FILE}"
    gzip -c "${MAP_FILE}" > "${MAP_FILE}.gz"

    marker_count="$(awk -F'\t' 'NF>=3 && !seen[$3]++{n++} END{print n+0}' "${MAP_FILE}")"
    (( marker_count >= ~{min_markers} )) || {
      echo "[ERROR] mTRAc 仅提取到 ${marker_count}/129 个 marker，低于阈值 ~{min_markers}" >&2
      exit 1
    }
  >>>

  output {
    Array[File] database_files = glob("mtrac_databases/assembly_db/*")
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: memory_gb + " GB"
    disks: "local-disk " + disk_gb + " SSD"
  }
}

task MTRAcSampleV2 {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    File? mgs_input
    Array[File] mtrac_database_files
    Array[File] extra_mgs
    Int threads
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    DB_NAME="assembly_db"
    EXEC_DIR="$(pwd)"
    DB_ROOT="${EXEC_DIR}/localized_mtrac_databases"
    DB_PATH="${DB_ROOT}/${DB_NAME}"
    RESULT_DIR="${EXEC_DIR}/result"
    mkdir -p "${DB_ROOT}" "${RESULT_DIR}" "${DB_PATH}"
    [[ -d /opt/mtrac/databases/hmm && -d /opt/mtrac/databases/models ]] || {
      echo "[ERROR] 镜像缺少 /opt/mtrac/databases/{hmm,models}" >&2
      exit 1
    }
    cp -a /opt/mtrac/databases/hmm /opt/mtrac/databases/models "${DB_ROOT}/"
    database_files=( "~{sep='" "' mtrac_database_files}" )
    (( ${#database_files[@]} > 0 )) || {
      echo "[ERROR] mtrac_database_files 不能为空" >&2
      exit 1
    }
    for database_file in "${database_files[@]}"; do
      base="$(basename "${database_file}")"
      [[ ! -e "${DB_PATH}/${base}" ]] || {
        echo "[ERROR] mTRAc 数据库文件名重复: ${base}" >&2
        exit 1
      }
      ln -s "$(readlink -f "${database_file}")" "${DB_PATH}/${base}"
    done
    echo "[INFO] mTRAc DB_PATH=${DB_PATH}"
    ls -la "${DB_PATH}"

    args=(
      -n "~{sample_id}"
      -o "${RESULT_DIR}"
      -d "${DB_NAME}"
      --database-path "${DB_PATH}"
      --threads "~{threads}"
    )
    if [[ -n "~{fastq_r1}" ]]; then args+=( -1 "~{fastq_r1}" ); fi
    if [[ -n "~{fastq_r2}" ]]; then args+=( -2 "~{fastq_r2}" ); fi
    if [[ -n "~{mgs_input}" ]]; then args+=( -m "~{mgs_input}" ); fi
    # write_lines([]) 会生成空文件，避免空数组被 Bash 解释成一个空路径。
    # 逐行读取也不会拆分包含空格的文件路径。
    while IFS= read -r extra; do
      [[ -n "${extra}" ]] || continue
      args+=( --extra-mgs-file "${extra}" )
    done < "~{write_lines(extra_mgs)}"
    printf '[INFO] run_mtrac_sample.sh'
    printf ' %q' "${args[@]}"
    printf '\n'
    bash /app/scripts/run_mtrac_sample.sh "${args[@]}"
    cp "${RESULT_DIR}/~{sample_id}_mtrac_growth.csv" "~{sample_id}_mtrac_growth.csv"
  >>>

  output {
    File growth_csv = sample_id + "_mtrac_growth.csv"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: memory_gb + " GB"
    disks: "local-disk " + disk_gb + " SSD"
  }
}
