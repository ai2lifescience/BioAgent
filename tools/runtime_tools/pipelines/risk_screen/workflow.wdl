version 1.0

## ScreenMec -- biological-sequence biosecurity screening pipeline
##
## Three-step cascade filter:
##   Step 1: Bowtie2 against the biorisk database -> FLAG high-risk sequences
##   Step 2: blastx against UniRef100 + FunSoCs virulence screen -> FLAG toxin-related sequences
##   Step 3: blastn against NT + pathogen lineage ID + low-concern exclusion -> FLAG pathogen sequences
##
## Submit to Cromwell:
##   java -jar cromwell.jar run screenmec.wdl \
##     --inputs inputs.example.json \
##     -Dconfig.screenmec/wdl/cromwell.example.conf
##
## Note: String database paths must be bind-mounted into the container via Cromwell docker-options;
##       pass the Bowtie2/BLAST database prefix (e.g. .../ScreenMec/biorisk), not the ScreenMec directory itself.
##
## Docker image build:
##   docker build -t cncb/screenmec:v1.0 -f Dockerfile .
##   (must include: bowtie2, blast+, python(3.9+), biopython, pandas, pytaxonkit,
##             and the /app/run_pipeline.py script)

workflow ScreenMec {
  input {
    # ============================================================
    # I/O
    # ============================================================
    File query_fasta
    String sample_id = ""
    Int threads = 40

    # ============================================================
    # Databases
    #   - File: localized into the container by Cromwell
    #   - String: path already mounted in the container (biorisk_index, uniref_db, nt_db, taxonkit_data_dir, benign_fasta_db)
    # ============================================================
    # Bowtie2 index prefix (already mounted in the container, e.g. .../biorisk)
    String biorisk_index

    # UniRef100 BLAST protein database prefix (already mounted in the container, e.g. .../UNIREF100.mini)
    String uniref_db

    # FunSoCs virulence-function database
    File funsocs_tsv
    File funsocs_pck

    # NT core BLAST database prefix (already mounted in the container, e.g. .../core_nt)
    String nt_db

    # Regulated taxonomy ID list
    File regulated_taxids

    # TaxonKit data directory (already mounted in the container, e.g. .../taxonkit)
    String taxonkit_data_dir

    # Low-concern benign-sequence BLAST database prefix (already mounted in the container, e.g. .../benign.fasta)
    String benign_fasta_db

    # ============================================================
    # blastx parameters
    # ============================================================
    Float blastx_evalue = 0.0000000001
    Int blastx_max_target_seqs = 500

    # ============================================================
    # blastn parameters (NT database)
    # ============================================================
    Float blastn_evalue = 10
    Int blastn_max_target_seqs = 50
    Int blastn_culling_limit = 5

    # ============================================================
    # low-concern exclusion parameters
    # ============================================================
    Float low_concern_min_coverage = 0.8
    Float low_concern_max_evalue = 0.00001
    Float low_concern_min_identity = 90.0

    # ============================================================
    # runtime resources
    # ============================================================
    String docker_image = "cncb/screenmec:v1.0"
    Int cpu = 40
    Int memory_gb = 64
    # staging large databases such as core_nt needs enough local disk
    Int disk_gb = 300
  }

  String sample = if (sample_id != "") then sample_id
                  else sub(basename(query_fasta), "\\.[^.]*$", "")

  call run_screenmec {
    input:
      query_fasta      = query_fasta,
      sample           = sample,
      threads          = threads,
      biorisk_index    = biorisk_index,
      uniref_db        = uniref_db,
      funsocs_tsv      = funsocs_tsv,
      funsocs_pck      = funsocs_pck,
      nt_db            = nt_db,
      regulated_taxids = regulated_taxids,
      taxonkit_data_dir = taxonkit_data_dir,
      benign_fasta_db  = benign_fasta_db,
      blastx_evalue    = blastx_evalue,
      blastx_max_target_seqs = blastx_max_target_seqs,
      blastn_evalue    = blastn_evalue,
      blastn_max_target_seqs = blastn_max_target_seqs,
      blastn_culling_limit   = blastn_culling_limit,
      low_concern_min_coverage = low_concern_min_coverage,
      low_concern_max_evalue   = low_concern_max_evalue,
      low_concern_min_identity = low_concern_min_identity,
      docker_image     = docker_image,
      cpu              = cpu,
      memory_gb        = memory_gb,
      disk_gb          = disk_gb
  }

  output {
    File result_tsv = run_screenmec.result_tsv
  }
}


task run_screenmec {
  input {
    File   query_fasta
    String sample
    Int    threads

    String biorisk_index
    String uniref_db
    File   funsocs_tsv
    File   funsocs_pck
    String nt_db
    File   regulated_taxids
    String taxonkit_data_dir
    String benign_fasta_db

    Float  blastx_evalue
    Int    blastx_max_target_seqs
    Float  blastn_evalue
    Int    blastn_max_target_seqs
    Int    blastn_culling_limit
    Float  low_concern_min_coverage
    Float  low_concern_max_evalue
    Float  low_concern_min_identity

    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  String result_file = sample + ".screenmec.tsv"

  command <<<
    set -euo pipefail

    echo "========================================"
    echo "ScreenMec Pipeline"
    echo "Sample: ~{sample}"
    echo "Threads: ~{threads}"
    echo "========================================"

    echo "=== [CHECK] /data mount ==="
    ls /data/ && echo "OK: /data mounted" || echo "FAIL: /data not mounted"
    ls ~{biorisk_index}* >/dev/null 2>&1 && echo "OK: biorisk files found" || echo "FAIL: biorisk files not found"
    echo "=============================="

    python3 /app/run_pipeline.py \
      --input           ~{query_fasta} \
      --output          "~{result_file}" \
      --threads         ~{threads} \
      --biorisk-index   ~{biorisk_index} \
      --uniref-db       ~{uniref_db} \
      --funsocs-tsv     ~{funsocs_tsv} \
      --funsocs-pck     ~{funsocs_pck} \
      --nt-db           ~{nt_db} \
      --regulated-taxids ~{regulated_taxids} \
      --taxonkit-data   ~{taxonkit_data_dir} \
      --benign-fasta    ~{benign_fasta_db} \
      --blastx-evalue           ~{blastx_evalue} \
      --blastx-max-target-seqs  ~{blastx_max_target_seqs} \
      --blastn-evalue           ~{blastn_evalue} \
      --blastn-max-target-seqs  ~{blastn_max_target_seqs} \
      --blastn-culling-limit    ~{blastn_culling_limit} \
      --low-concern-min-coverage  ~{low_concern_min_coverage} \
      --low-concern-max-evalue    ~{low_concern_max_evalue} \
      --low-concern-min-identity  ~{low_concern_min_identity}

    echo "========================================"
    echo "ScreenMec pipeline completed."
    echo "Result: ~{result_file}"
    echo "========================================"
  >>>

  output {
    File result_tsv = result_file
  }

  runtime {
    docker: docker_image
    cpu:    cpu
    memory: memory_gb + " GB"
    disks:  "local-disk " + disk_gb + " SSD"
  }
}
