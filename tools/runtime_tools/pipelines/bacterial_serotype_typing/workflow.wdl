version 1.0

workflow SerotypeTyping {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    File? assembly

    # seqsero2 | ectyper
    String tool = "seqsero2"

    String docker_image = "cncb/serotype-typing:v1.0"
    Int cpu = 4
    Int memory_gb = 16
    Int disk_gb = 50
  }

  Boolean run_seqsero2 = tool == "seqsero2"
  Boolean run_ectyper = tool == "ectyper"

  call ValidateSerotypeTool {
    input:
      tool = tool,
      docker_image = docker_image
  }

  if (run_seqsero2) {
    call RunSeqSero2 {
      input:
        sample_id = sample_id,
        fastq_r1 = fastq_r1,
        fastq_r2 = fastq_r2,
        assembly = assembly,
        validation_marker = ValidateSerotypeTool.marker,
        docker_image = docker_image,
        cpu = cpu,
        memory_gb = memory_gb,
        disk_gb = disk_gb
    }
  }

  if (run_ectyper) {
    call RunECTyper {
      input:
        sample_id = sample_id,
        fastq_r1 = fastq_r1,
        fastq_r2 = fastq_r2,
        assembly = assembly,
        validation_marker = ValidateSerotypeTool.marker,
        docker_image = docker_image,
        cpu = cpu,
        memory_gb = memory_gb,
        disk_gb = disk_gb
    }
  }

  Array[File] tool_summaries = select_all([RunSeqSero2.summary_tsv, RunECTyper.summary_tsv])

  call CollectSerotype {
    input:
      summary_files = tool_summaries,
      validation_marker = ValidateSerotypeTool.marker,
      docker_image = docker_image
  }

  output {
    File serotype_summary_tsv = CollectSerotype.summary_tsv
    File? seqsero2_result_tsv = RunSeqSero2.result_tsv
    File? seqsero2_log = RunSeqSero2.log_file
    File? ectyper_result_tsv = RunECTyper.result_tsv
    File? ectyper_log = RunECTyper.log_file
  }
}

task ValidateSerotypeTool {
  input {
    String tool
    String docker_image
  }

  command <<<
    set -euo pipefail
    case "~{tool}" in
      seqsero2|ectyper) ;;
      *)
        echo "ERROR: tool must be one of: seqsero2, ectyper; got '~{tool}'" >&2
        exit 2
        ;;
    esac
    touch valid-tool.marker
  >>>

  output {
    File marker = "valid-tool.marker"
  }

  runtime {
    docker: docker_image
    cpu: 1
    memory: "1 GB"
    disks: "local-disk 1 SSD"
  }
}

task RunSeqSero2 {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    File? assembly
    File validation_marker
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    test -f "~{validation_marker}"
    mkdir -p work outputs runtime/home runtime/tmp runtime/cache
    export HOME="${PWD}/runtime/home"
    export TMPDIR="${PWD}/runtime/tmp"
    export XDG_CACHE_HOME="${PWD}/runtime/cache"
    export PATH="/opt/conda/envs/seqsero2/bin:/opt/conda/bin:${PATH}"

    INPUTS=()
    DATA_TYPE=3
    if [ -n "~{default="" assembly}" ]; then
      INPUTS=("~{default="" assembly}")
      DATA_TYPE=4
    elif [ -n "~{default="" fastq_r1}" ]; then
      INPUTS=("~{default="" fastq_r1}")
    else
      echo "ERROR: either fastq_r1 or assembly is required" >&2
      exit 2
    fi
    if [ -n "~{default="" fastq_r2}" ] && [ "${DATA_TYPE}" != 4 ]; then
      INPUTS+=("~{default="" fastq_r2}")
      DATA_TYPE=2
    fi

    SeqSero2_package.py \
      -m k \
      -t "${DATA_TYPE}" \
      -i "${INPUTS[@]}" \
      -d work \
      -n "~{sample_id}" \
      -p ~{cpu} \
      > outputs/seqsero2.log 2>&1

    RESULT=""
    if [ -s work/SeqSero_result.tsv ]; then
      RESULT=work/SeqSero_result.tsv
    elif [ -s "work/~{sample_id}_result.tsv" ]; then
      RESULT="work/~{sample_id}_result.tsv"
    else
      RESULT=$(find work -maxdepth 2 -type f -name '*result.tsv' -print -quit)
    fi
    if [ -z "${RESULT}" ] || [ ! -s "${RESULT}" ]; then
      echo "ERROR: SeqSero2 result TSV was not found" >&2
      exit 3
    fi
    cp "${RESULT}" outputs/seqsero2.result.tsv

    python3 - "~{sample_id}" outputs/seqsero2.result.tsv outputs/seqsero2.summary.tsv <<'PY'
import csv
import sys

sample_id, src, dst = sys.argv[1:]
with open(src, encoding="utf-8", errors="replace", newline="") as handle:
    table = list(csv.reader(handle, delimiter="\t"))

# SeqSero2 releases have used both a wide header+row table and a vertical
# key/value table. Normalize either representation.
if len(table) >= 2 and len(table[0]) > 2:
    row = dict(zip(table[0], table[1]))
else:
    row = {cells[0].rstrip(":").strip(): cells[1].strip()
           for cells in table if len(cells) >= 2}

def pick(*names):
    normalized = {k.strip().lower().replace("_", " "): v for k, v in row.items() if k}
    for name in names:
        value = normalized.get(name.lower().replace("_", " "), "")
        if value:
            return value
    return ""

with open(dst, "w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
    writer.writerow(["sample_id", "tool", "serotype", "o_antigen", "h_antigen"])
    writer.writerow([
        sample_id,
        "seqsero2",
        pick("Predicted serotype", "Predicted antigenic profile"),
        pick("Predicted O antigen", "O antigen prediction"),
        pick("Predicted H1 antigen", "Predicted H antigen", "H1 antigen prediction"),
    ])
PY
  >>>

  output {
    File result_tsv = "outputs/seqsero2.result.tsv"
    File summary_tsv = "outputs/seqsero2.summary.tsv"
    File log_file = "outputs/seqsero2.log"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}

task RunECTyper {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    File? assembly
    File validation_marker
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    test -f "~{validation_marker}"
    mkdir -p work outputs input runtime/home runtime/tmp runtime/cache runtime/ref
    export HOME="${PWD}/runtime/home"
    export TMPDIR="${PWD}/runtime/tmp"
    export XDG_CACHE_HOME="${PWD}/runtime/cache"
    export PATH="/opt/conda/envs/ectyper/bin:/opt/conda/bin:${PATH}"

    # ECTyper 会检查 sketch 旁的 .txt，并可能在运行时访问相邻路径。
    # 两个文件都链接到 task 可写目录，避免直接使用只读的 /opt 路径。
    ln -s /opt/ectyper-ref/EnteroRef_GTDBSketch_20231003_V2.msh \
      runtime/ref/EnteroRef_GTDBSketch_20231003_V2.msh
    ln -s /opt/ectyper-ref/EnteroRef_GTDBSketch_20231003_V2.msh.txt \
      runtime/ref/EnteroRef_GTDBSketch_20231003_V2.msh.txt

    trap 'status=$?; if [ -f outputs/ectyper.log ]; then tail -n 100 outputs/ectyper.log >&2; fi; exit ${status}' ERR

    # ECTyper 将一个输入文件视作一个样本；双端 gzip FASTQ 合并为合法的
    # concatenated-gzip 文件，避免 R1/R2 被当成两个样本。
    append_fastq() {
      case "$1" in
        *.gz) gzip -cd "$1" ;;
        *) cat "$1" ;;
      esac
    }
    if [ -n "~{default="" assembly}" ]; then
      cp "~{default="" assembly}" input/~{sample_id}.fasta
      ECTYPER_INPUT="input/~{sample_id}.fasta"
    elif [ -n "~{default="" fastq_r1}" ]; then
      append_fastq "~{default="" fastq_r1}" > input/~{sample_id}.fastq
      ECTYPER_INPUT="input/~{sample_id}.fastq"
    else
      echo "ERROR: either fastq_r1 or assembly is required" >&2
      exit 2
    fi
    if [ -n "~{default="" fastq_r2}" ] && [ -n "~{default="" fastq_r1}" ]; then
      append_fastq "~{default="" fastq_r2}" >> input/~{sample_id}.fastq
    fi

    /usr/local/bin/ectyper-readonly \
      -i "${ECTYPER_INPUT}" \
      -o work \
      -r "${PWD}/runtime/ref/EnteroRef_GTDBSketch_20231003_V2.msh" \
      -c ~{cpu} \
      > outputs/ectyper.log 2>&1

    test -s work/output.tsv
    cp work/output.tsv outputs/ectyper.result.tsv

    python3 - "~{sample_id}" outputs/ectyper.result.tsv outputs/ectyper.summary.tsv <<'PY'
import csv
import sys

sample_id, src, dst = sys.argv[1:]
with open(src, encoding="utf-8", errors="replace", newline="") as handle:
    rows = list(csv.DictReader(handle, delimiter="\t"))
row = rows[0] if rows else {}
normalized = {k.strip().lower().replace("_", "-"): v for k, v in row.items() if k}

def pick(*names):
    for name in names:
        value = normalized.get(name.lower().replace("_", "-"), "")
        if value:
            return value
    return ""

o_type = pick("O-type", "O type")
h_type = pick("H-type", "H type")
serotype = ":".join(x for x in (o_type, h_type) if x)
with open(dst, "w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
    writer.writerow(["sample_id", "tool", "serotype", "o_antigen", "h_antigen"])
    writer.writerow([sample_id, "ectyper", serotype, o_type, h_type])
PY
  >>>

  output {
    File result_tsv = "outputs/ectyper.result.tsv"
    File summary_tsv = "outputs/ectyper.summary.tsv"
    File log_file = "outputs/ectyper.log"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}

task CollectSerotype {
  input {
    Array[File] summary_files
    File validation_marker
    String docker_image
  }

  command <<<
    set -euo pipefail
    test -f "~{validation_marker}"
    printf 'sample_id\ttool\tserotype\to_antigen\th_antigen\n' > serotype.summary.tsv
    for result in ~{sep=' ' summary_files}; do
      tail -n +2 "${result}" >> serotype.summary.tsv
    done
  >>>

  output {
    File summary_tsv = "serotype.summary.tsv"
  }

  runtime {
    docker: docker_image
    cpu: 1
    memory: "1 GB"
    disks: "local-disk 1 SSD"
  }
}
