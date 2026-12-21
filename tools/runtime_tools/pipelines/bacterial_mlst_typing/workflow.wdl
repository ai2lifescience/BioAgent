version 1.0

workflow MlstTyping {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    File? assembly

    # FASTQ 模式必填；assembly 模式可留空。
    String species = ""

    # 容器内可见的数据库根目录；使用 String 避免 Cromwell 本地化整个数据库。
    # FASTQ 模式的实际 prefix 为 <database_dir>/<species>/<species小写>；assembly 模式可留空。
    String database_dir = ""

    String docker_image = "cncb/mlst-typing:v1.0"
    Int cpu = 4
    Int memory_gb = 8
    Int disk_gb = 30
  }

  Boolean use_fastq = defined(fastq_r1)
  Boolean use_assembly = defined(assembly)

  call ValidateMlstInputs {
    input:
      fastq_r1 = fastq_r1,
      fastq_r2 = fastq_r2,
      assembly = assembly,
      species = species,
      database_dir = database_dir,
      docker_image = docker_image
  }

  if (use_fastq) {
    call RunStringMlst {
      input:
        sample_id = sample_id,
        fastq_r1 = fastq_r1,
        fastq_r2 = fastq_r2,
        species = species,
        database_dir = database_dir,
        validation_marker = ValidateMlstInputs.marker,
        docker_image = docker_image,
        cpu = cpu,
        memory_gb = memory_gb,
        disk_gb = disk_gb
    }
  }

  if (use_assembly) {
    call RunAssemblyMlst {
      input:
        sample_id = sample_id,
        assembly = assembly,
        species = species,
        validation_marker = ValidateMlstInputs.marker,
        docker_image = docker_image,
        cpu = cpu,
        memory_gb = memory_gb,
        disk_gb = disk_gb
    }
  }

  output {
    File mlst_result_tsv = select_first([RunStringMlst.result_tsv, RunAssemblyMlst.result_tsv])
    File mlst_summary_tsv = select_first([RunStringMlst.summary_tsv, RunAssemblyMlst.summary_tsv])
    File mlst_log = select_first([RunStringMlst.log_file, RunAssemblyMlst.log_file])
  }
}

task ValidateMlstInputs {
  input {
    File? fastq_r1
    File? fastq_r2
    File? assembly
    String species
    String database_dir
    String docker_image
  }

  command <<<
    set -euo pipefail

    HAS_R1=false
    HAS_R2=false
    HAS_ASSEMBLY=false
    [ -n "~{default="" fastq_r1}" ] && HAS_R1=true
    [ -n "~{default="" fastq_r2}" ] && HAS_R2=true
    [ -n "~{default="" assembly}" ] && HAS_ASSEMBLY=true

    if [ "${HAS_R1}" = "${HAS_ASSEMBLY}" ]; then
      echo "ERROR: provide exactly one input type: fastq_r1 (with optional fastq_r2), or assembly" >&2
      exit 2
    fi
    if [ "${HAS_R2}" = true ] && [ "${HAS_R1}" = false ]; then
      echo "ERROR: fastq_r2 cannot be provided without fastq_r1" >&2
      exit 2
    fi
    if [ "${HAS_R1}" = true ] && { [ -z "~{species}" ] || [ -z "~{database_dir}" ]; }; then
      echo "ERROR: species and database_dir are required for FASTQ input" >&2
      exit 2
    fi

    touch valid-input.marker
  >>>

  output {
    File marker = "valid-input.marker"
  }

  runtime {
    docker: docker_image
    cpu: 1
    memory: "1 GB"
    disks: "local-disk 1 SSD"
  }
}

task RunStringMlst {
  input {
    String sample_id
    File? fastq_r1
    File? fastq_r2
    String species
    String database_dir
    File validation_marker
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    test -f "~{validation_marker}"

    SOURCE_DB_PREFIX="~{database_dir}/~{species}/db"
    if [ ! -s "${SOURCE_DB_PREFIX}_35.txt" ] || [ ! -s "${SOURCE_DB_PREFIX}_profile.txt" ]; then
      echo "ERROR: incomplete stringMLST database for species '~{species}' under ${SOURCE_DB_PREFIX}" >&2
      exit 2
    fi

    mkdir -p outputs

    # stringMLST 会在 -P prefix 旁写内部 .log。数据库是只读挂载，因此只把
    # 数据库文件链接到 task 工作目录；大文件仍从原路径读取，不进行复制。
    DB_PREFIX_NAME=$(basename "${SOURCE_DB_PREFIX}")
    LOCAL_DB_PREFIX="${PWD}/${DB_PREFIX_NAME}"
    found_db_file=false
    for db_file in "${SOURCE_DB_PREFIX}"*; do
      [ -f "${db_file}" ] || continue
      case "${db_file}" in
        *.log) continue ;;
      esac
      ln -s "${db_file}" "${PWD}/$(basename "${db_file}")"
      found_db_file=true
    done
    if [ "${found_db_file}" != true ]; then
      echo "ERROR: no stringMLST database files found for prefix ${SOURCE_DB_PREFIX}" >&2
      exit 2
    fi

    READ_ARGS=(-1 "~{default="" fastq_r1}")
    if [ -n "~{default="" fastq_r2}" ]; then
      READ_ARGS+=(-2 "~{default="" fastq_r2}")
    else
      READ_ARGS+=(-s)
    fi

    stringMLST.py --predict \
      "${READ_ARGS[@]}" \
      -P "${LOCAL_DB_PREFIX}" \
      -o outputs/mlst.raw.tsv \
      > outputs/mlst.log 2>&1

    if [ ! -s outputs/mlst.raw.tsv ]; then
      echo "ERROR: stringMLST did not produce a result" >&2
      exit 3
    fi

    # stringMLST 输出第一行是 Sample/locus.../ST 表头，第二行才是预测。
    python3 - "~{sample_id}" "~{species}" outputs/mlst.raw.tsv outputs/mlst.summary.tsv <<'PY'
import csv
import sys

sample_id, species, src, dst = sys.argv[1:]
with open(src, encoding="utf-8", errors="replace", newline="") as handle:
    table = [row for row in csv.reader(handle, delimiter="\t") if row]
if len(table) < 2:
    raise SystemExit("stringMLST result is missing its header or prediction row")

header, values = table[0], table[1]
record = dict(zip(header, values))
st_key = next((key for key in header if key.strip().upper() == "ST"), None)
if st_key is None:
    raise SystemExit("stringMLST result has no ST column")

ignored = {st_key, header[0]}
alleles = ";".join(f"{key}({record.get(key, '')})" for key in header if key not in ignored)
with open(dst, "w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
    writer.writerow(["sample_id", "input_type", "species", "scheme", "sequence_type", "alleles"])
    writer.writerow([sample_id, "fastq", species, "", record.get(st_key, ""), alleles])
PY
  >>>

  output {
    File result_tsv = "outputs/mlst.raw.tsv"
    File summary_tsv = "outputs/mlst.summary.tsv"
    File log_file = "outputs/mlst.log"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}

task RunAssemblyMlst {
  input {
    String sample_id
    File? assembly
    String species
    File validation_marker
    String docker_image
    Int cpu
    Int memory_gb
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    test -f "~{validation_marker}"
    mkdir -p outputs

    mlst --nopath "~{default="" assembly}" \
      > outputs/mlst.raw.tsv \
      2> outputs/mlst.log

    if [ ! -s outputs/mlst.raw.tsv ]; then
      echo "ERROR: mlst did not produce a result" >&2
      exit 3
    fi

    python3 - "~{sample_id}" "~{species}" outputs/mlst.raw.tsv outputs/mlst.summary.tsv <<'PY'
import csv
import sys

sample_id, species, src, dst = sys.argv[1:]
with open(src, encoding="utf-8", errors="replace", newline="") as handle:
    row = next((record for record in csv.reader(handle, delimiter="\t") if record), [])
if len(row) < 3:
    raise SystemExit("mlst result has fewer than three columns")

scheme = row[1]
sequence_type = row[2]
alleles = ";".join(row[3:])
with open(dst, "w", encoding="utf-8", newline="") as handle:
    writer = csv.writer(handle, delimiter="\t", lineterminator="\n")
    writer.writerow(["sample_id", "input_type", "species", "scheme", "sequence_type", "alleles"])
    writer.writerow([sample_id, "assembly", species, scheme, sequence_type, alleles])
PY
  >>>

  output {
    File result_tsv = "outputs/mlst.raw.tsv"
    File summary_tsv = "outputs/mlst.summary.tsv"
    File log_file = "outputs/mlst.log"
  }

  runtime {
    docker: docker_image
    cpu: cpu
    memory: "~{memory_gb} GB"
    disks: "local-disk ~{disk_gb} SSD"
  }
}
