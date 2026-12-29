version 1.0

workflow StrainCoPTRV2 {
  input {
    String sample_id
    File fastq_r1
    File? fastq_r2

    # Single reference genome FASTA selected by assembly; the index is created by an internal WDL task.
    File assembly_fasta

    Int min_reads = 2500
    Int threads = 16
    String docker_image = "image.cncb.ac.cn/mscan/strain-coptr:v2.0"
    Int cpu = 16
    Int memory_gb = 64
    Int disk_gb = 500
  }

  call BuildCoPTRIndex {
    input:
      assembly_fasta = assembly_fasta,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }

  call CoPTRSampleV2 {
    input:
      sample_id = sample_id,
      fastq_r1 = fastq_r1,
      fastq_r2 = fastq_r2,
      coptr_index_files = BuildCoPTRIndex.index_files,
      min_reads = min_reads,
      threads = threads,
      docker_image = docker_image,
      cpu = cpu,
      memory_gb = memory_gb,
      disk_gb = disk_gb
  }

  output {
    File log2ptr_csv = CoPTRSampleV2.log2ptr_csv
  }
}

task BuildCoPTRIndex {
  input {
    File assembly_fasta
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    mkdir -p coptr_index
    INDEX_PREFIX="coptr_index/coptr_index"
    coptr index "~{assembly_fasta}" "${INDEX_PREFIX}"
    [[ -f "${INDEX_PREFIX}.genomes" ]] || {
      echo "[ERROR] CoPTR index did not produce ${INDEX_PREFIX}.genomes" >&2
      exit 1
    }
  >>>

  output {
    Array[File] index_files = glob("coptr_index/*")
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: memory_gb + " GB"
    disks: "local-disk " + disk_gb + " SSD"
  }
}

task CoPTRSampleV2 {
  input {
    String sample_id
    File fastq_r1
    File? fastq_r2
    Array[File] coptr_index_files
    Int min_reads
    Int threads
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    INDEX_DIR="localized_coptr_index"
    mkdir -p "${INDEX_DIR}"
    index_files=( "~{sep='" "' coptr_index_files}" )
    (( ${#index_files[@]} > 0 )) || {
      echo "[ERROR] coptr_index_files must not be empty" >&2
      exit 1
    }
    for index_file in "${index_files[@]}"; do
      base="$(basename "${index_file}")"
      [[ ! -e "${INDEX_DIR}/${base}" ]] || {
        echo "[ERROR] duplicate CoPTR index filename: ${base}" >&2
        exit 1
      }
      ln -s "$(readlink -f "${index_file}")" "${INDEX_DIR}/${base}"
    done
    shopt -s nullglob
    genomes_files=( "${INDEX_DIR}"/*.genomes )
    shopt -u nullglob
    (( ${#genomes_files[@]} == 1 )) || {
      echo "[ERROR] coptr_index_files must contain exactly one .genomes file" >&2
      exit 1
    }
    # The v2.0 image accepts the prebuilt Bowtie2/CoPTR index prefix.
    INDEX_PREFIX="${genomes_files[0]%.genomes}"

    OUT_DIR="strain_coptr_~{sample_id}"
    mkdir -p "${OUT_DIR}"
    args=(
      -n "~{sample_id}"
      -1 "~{fastq_r1}"
      -o "${OUT_DIR}"
      --index-prefix "${INDEX_PREFIX}"
      --min-reads "~{min_reads}"
      --threads "~{threads}"
    )
    if [[ -n "~{fastq_r2}" ]]; then args+=( -2 "~{fastq_r2}" ); fi
    bash /app/scripts/run_coptr_sample.sh "${args[@]}"
    cp "${OUT_DIR}/~{sample_id}_coptr_log2ptr.csv" "~{sample_id}_coptr_log2ptr.csv"
  >>>

  output {
    File log2ptr_csv = sample_id + "_coptr_log2ptr.csv"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: memory_gb + " GB"
    disks: "local-disk " + disk_gb + " SSD"
  }
}
