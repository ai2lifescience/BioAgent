version 1.0

## TCDB metagenome annotation (reads, no assembly)
##
## FASTQ -> DIAMOND blastx. backend is fixed to diamond; TMbed is unavailable.
## Optional R2 is searched as a second FASTQ and is not treated as paired-end.
## All runtime parameters are workflow inputs; config.yaml is not read.
## Databases are passed as String paths and mounted by the runtime; Cromwell does not localize them.

workflow TcdbAnnotatorMetagenome {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2

    String diamond_db
    String metadata
    String db_version = "TCDB 2026-08-23"

    Int threads = 8
    Int min_read_length = 0

    Float min_identity = 80.0
    Float min_query_coverage = 0.0
    Float min_subject_coverage = 0.0
    Float max_evalue = 0.00001
    Int   max_target_seqs = 25
    Int   min_alignment_length = 30

    String diamond_executable = "diamond"
    String diamond_blastx_options = ""

    Array[String] metadata_fields = [
      "subject_id=subject_id",
      "tcid=tcid",
      "protein_name=protein_name",
      "family_name=family_name",
      "system_name=system_name",
      "description=description",
      "substrate=substrate",
      "organism=organism"
    ]

    String pipeline_dir = "/opt/tcdb-annotator-v2"
    String docker_image = "cncb/tcdb-annotator:v1.0"
    Int    memory_gb = 32
    Int    disk_gb = 200
  }

  call RunTcdbMetagenome {
    input:
      sample_id              = sample_id,
      fastq_r1               = fastq_r1,
      fastq_r2               = fastq_r2,
      diamond_db             = diamond_db,
      metadata               = metadata,
      db_version             = db_version,
      threads                = threads,
      min_read_length        = min_read_length,
      min_identity           = min_identity,
      min_query_coverage     = min_query_coverage,
      min_subject_coverage   = min_subject_coverage,
      max_evalue             = max_evalue,
      max_target_seqs        = max_target_seqs,
      min_alignment_length   = min_alignment_length,
      diamond_executable     = diamond_executable,
      diamond_blastx_options = diamond_blastx_options,
      metadata_fields        = metadata_fields,
      pipeline_dir           = pipeline_dir,
      docker_image           = docker_image,
      memory_gb              = memory_gb,
      disk_gb                = disk_gb
  }

  output {
    File hits      = RunTcdbMetagenome.hits
    File read_hits = RunTcdbMetagenome.read_hits
    File summary   = RunTcdbMetagenome.summary
    File qc        = RunTcdbMetagenome.qc
    File status    = RunTcdbMetagenome.status
    File manifest  = RunTcdbMetagenome.manifest
    File report    = RunTcdbMetagenome.report
    String sample  = sample_id
  }
}

task RunTcdbMetagenome {
  input {
    String sample_id
    File   fastq_r1
    File?  fastq_r2

    String diamond_db
    String metadata
    String db_version

    Int threads
    Int min_read_length

    Float min_identity
    Float min_query_coverage
    Float min_subject_coverage
    Float max_evalue
    Int   max_target_seqs
    Int   min_alignment_length

    String diamond_executable
    String diamond_blastx_options
    Array[String] metadata_fields

    String pipeline_dir
    String docker_image
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail

    INPUT_DIR="$PWD/wdl_reads"
    mkdir -p "$INPUT_DIR"
    ln -s "~{fastq_r1}" "$INPUT_DIR/$(basename "~{fastq_r1}")"
    if [[ -n "~{fastq_r2}" && -f "~{fastq_r2}" ]]; then
      ln -s "~{fastq_r2}" "$INPUT_DIR/$(basename "~{fastq_r2}")"
    fi

    OUT_DIR="$PWD/tcdb_out"
    mkdir -p "$OUT_DIR"

    EXTRA_ARGS=()
    if [[ -n "~{diamond_blastx_options}" ]]; then
      EXTRA_ARGS+=(--diamond-blastx-options="~{diamond_blastx_options}")
    fi

    python "~{pipeline_dir}/workflow.py" run \
      --input "$INPUT_DIR" \
      --output "$OUT_DIR" \
      --sample-id "~{sample_id}" \
      --input-type reads \
      --backend diamond \
      --tm-prediction off \
      --threads ~{threads} \
      --min-read-length ~{min_read_length} \
      --diamond-db "~{diamond_db}" \
      --metadata "~{metadata}" \
      --db-version "~{db_version}" \
      --diamond-executable "~{diamond_executable}" \
      --min-identity ~{min_identity} \
      --min-query-coverage ~{min_query_coverage} \
      --min-subject-coverage ~{min_subject_coverage} \
      --max-evalue ~{max_evalue} \
      --max-target-seqs ~{max_target_seqs} \
      --min-alignment-length ~{min_alignment_length} \
      --metadata-field ~{sep=" --metadata-field " metadata_fields} \
      "${EXTRA_ARGS[@]}"
  >>>

  output {
    File hits      = "tcdb_out/tcdb_hits.tsv"
    File read_hits = "tcdb_out/tcdb_read_hits.tsv"
    File summary   = "tcdb_out/tcdb_summary.tsv"
    File qc        = "tcdb_out/qc.json"
    File status    = "tcdb_out/status.json"
    File manifest  = "tcdb_out/manifest.json"
    File report    = "tcdb_out/report.md"
  }

  runtime {
    docker: docker_image
    cpu:    threads
    memory: memory_gb + " GB"
    disks:  "local-disk " + disk_gb + " SSD"
  }
}
