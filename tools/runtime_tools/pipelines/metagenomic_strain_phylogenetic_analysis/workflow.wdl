version 1.0

## Strain PhlAn — Step 2: 多样本 StrainPhlAn4
##
## 前置: 每个样本单独跑 strain_meta.wdl，收集各次运行的 {sample_id}.json.bz2（consensus marker）
##
## 流程:
##   1. list clades (--print_clades_only)
##   2. 有可用 clade → 对每个 clade 跑 StrainPhlAn
##   3. 无可用 clade → 正常结束，不建树
##
## clade 选择:
##   - inputs 指定 clade → 仅跑指定的
##   - 未指定 → 对 print_clades_only.tsv 中全部 clade 依次运行
##
## 输出:
##   - print_clades_only.tsv 可用 clade 列表
##   - bestTree / mutation / polymorphic / info / profile 为各 clade 的结果文件（Array[File]）
##
## 镜像: cncb/strain-phlan:v1.0
## 构建: bash wdl/build_images.sh
## 提交:
##   java -jar cromwell.jar run strain_phlan.wdl \
##     --inputs inputs_strain.example.json \
##     -Dconfig.file=wdl/cromwell.conf

workflow StrainPhlAn {
  input {
    String task_name
    String? clade
    Array[File] consensus_markers
    Array[File] sample_profiles = []

    String metaphlan_db_dir
    String metaphlan_db_index

    File? reference_genome
    Int threads = 16

    String phlan_docker_image = "cncb/strain-phlan:v1.0"
    Int cpu = 16
    Int memory_gb = 64
    Int disk_gb = 500
  }

  String task_out = "strain_phlan_" + task_name

  call ListCladesAndRunStrainPhlAn {
    input:
      task_name          = task_name,
      task_out           = task_out,
      clade              = clade,
      marker_files       = consensus_markers,
      sample_profiles    = sample_profiles,
      metaphlan_db_dir   = metaphlan_db_dir,
      metaphlan_db_index = metaphlan_db_index,
      reference_genome   = reference_genome,
      threads            = threads,
      docker_image       = phlan_docker_image,
      cpu                = cpu,
      memory_gb          = memory_gb,
      disk_gb            = disk_gb
  }

  # Agent adapter: collect the per-clade File arrays into one downloadable archive.
  call CollectStrainPhlAnResults {
    input:
      print_clades_only_tsv = ListCladesAndRunStrainPhlAn.print_clades_only_tsv,
      result_files = flatten([
        ListCladesAndRunStrainPhlAn.strainphlan_best_tree,
        ListCladesAndRunStrainPhlAn.strainphlan_mutation,
        ListCladesAndRunStrainPhlAn.strainphlan_polymorphic,
        ListCladesAndRunStrainPhlAn.strainphlan_info,
        ListCladesAndRunStrainPhlAn.strainphlan_profile
      ]),
      docker_image = phlan_docker_image,
      disk_gb = disk_gb
  }

  output {
    File        print_clades_only_tsv   = ListCladesAndRunStrainPhlAn.print_clades_only_tsv
    Array[File] strainphlan_best_tree   = ListCladesAndRunStrainPhlAn.strainphlan_best_tree
    Array[File] strainphlan_mutation    = ListCladesAndRunStrainPhlAn.strainphlan_mutation
    Array[File] strainphlan_polymorphic = ListCladesAndRunStrainPhlAn.strainphlan_polymorphic
    Array[File] strainphlan_info        = ListCladesAndRunStrainPhlAn.strainphlan_info
    Array[File] strainphlan_profile     = ListCladesAndRunStrainPhlAn.strainphlan_profile
    File        results_archive        = CollectStrainPhlAnResults.results_archive
  }
}


task ListCladesAndRunStrainPhlAn {
  input {
    String task_name
    String task_out
    String? clade
    Array[File] marker_files
    Array[File] sample_profiles

    String metaphlan_db_dir
    String metaphlan_db_index
    File?  reference_genome
    Int    threads

    String docker_image
    Int    cpu
    Int    memory_gb
    Int    disk_gb
  }

  command <<<
    set -euo pipefail
    export MPLBACKEND=agg

    OUT_DIR="~{task_out}"
    mkdir -p "${OUT_DIR}"

    export METAPHLAN_DB_DIR="~{metaphlan_db_dir}"
    export METAPHLAN_BOWTIE2DB="~{metaphlan_db_dir}"
    DB_PKL="~{metaphlan_db_dir}/~{metaphlan_db_index}.pkl"
    if [ ! -f "${DB_PKL}" ]; then
      echo "[ERROR] MetaPhlAn DB not visible in container: ${DB_PKL}" >&2
      exit 1
    fi

    MARKERS=()
    for f in ~{sep=' ' marker_files}; do
      if [ -s "${f}" ]; then
        MARKERS+=("${f}")
      fi
    done

    if [ "${#MARKERS[@]}" -eq 0 ]; then
      echo "[ERROR] no valid consensus markers" >&2
      exit 1
    fi

    REF_ARG=()
    if [ -n "~{reference_genome}" ] && [ -f "~{reference_genome}" ]; then
      REF_ARG=( --ref "~{reference_genome}" )
    fi

    echo "[INFO] list available clades ..."
    bash /app/scripts/list_available_clades.sh \
      -o "${OUT_DIR}" \
      -n "~{task_name}" \
      --db-dir "~{metaphlan_db_dir}" \
      --db-index "~{metaphlan_db_index}" \
      -- "${MARKERS[@]}"

    if [ -f "${OUT_DIR}/print_clades_only.tsv" ]; then
      cp -f "${OUT_DIR}/print_clades_only.tsv" print_clades_only.tsv
    elif [ ! -f print_clades_only.tsv ]; then
      printf 'Clade\tNumber_of_samples\tSamples\n' > print_clades_only.tsv
    fi

    CLADES=()
    if [ -n "~{clade}" ]; then
      CLADES=("~{clade}")
      echo "[INFO] use user-specified clade: ~{clade}"
    elif [ -f "${OUT_DIR}/print_clades_only.tsv" ]; then
      mapfile -t CLADES < <(awk -F'\t' 'NR>1 && $1!="" { print $1 }' "${OUT_DIR}/print_clades_only.tsv")
      echo "[INFO] auto-selected ${#CLADES[@]} clade(s) from print_clades_only.tsv"
    fi

    if [ "${#CLADES[@]}" -eq 0 ]; then
      echo "[INFO] no available clades, skip StrainPhlAn"
      echo "skipped" > strainphlan_status.txt
      : > selected_clades.txt
      if [ ! -f print_clades_only.tsv ]; then
        printf 'Clade\tNumber_of_samples\tSamples\n' > print_clades_only.tsv
      fi
      exit 0
    fi

    printf '%s\n' "${CLADES[@]}" > selected_clades.txt
    echo "ran" > strainphlan_status.txt

    shopt -s nullglob
    for SELECTED in "${CLADES[@]}"; do
      echo "[INFO] running StrainPhlAn for clade: ${SELECTED}"
      bash /app/scripts/run_strainphlan.sh \
        -o "${OUT_DIR}" \
        -c "${SELECTED}" \
        --db-dir "~{metaphlan_db_dir}" \
        --db-index "~{metaphlan_db_index}" \
        --threads ~{threads} \
        "${REF_ARG[@]}" \
        -- "${MARKERS[@]}"

      SP_RESULT="${OUT_DIR}/strainphlan_output/${SELECTED}"
      SAFE="$(echo "${SELECTED}" | sed 's/[/ ]/__/g')"
      COPIED=0
      for f in "${SP_RESULT}"/*bestTree*.StrainPhlAn4.tre \
               "${SP_RESULT}"/*.mutation \
               "${SP_RESULT}"/*.polymorphic; do
        cp -f "${f}" .
        COPIED=$((COPIED + 1))
      done
      if [ -f "${SP_RESULT}/${SELECTED}.info" ]; then
        cp -f "${SP_RESULT}/${SELECTED}.info" "${SAFE}.strainphlan.info"
      fi
      PROFILE_OUT="${SAFE}.strainphlan.profile.txt"
      PROFILE_LINE=""
      if [ -f "${SP_RESULT}/profile.txt" ]; then
        PROFILE_LINE="$(grep -F "${SELECTED}" "${SP_RESULT}/profile.txt" | grep -v '^#' | head -1 || true)"
      fi
      if [ -z "${PROFILE_LINE}" ]; then
        for pf in ~{sep=' ' sample_profiles}; do
          if [ -f "${pf}" ]; then
            PROFILE_LINE="$(grep -F "${SELECTED}" "${pf}" | grep -v '^#' | head -1 || true)"
            if [ -n "${PROFILE_LINE}" ]; then
              break
            fi
          fi
        done
      fi
      if [ -n "${PROFILE_LINE}" ]; then
        echo "${PROFILE_LINE}" > "${PROFILE_OUT}"
      fi
      if [ "${COPIED}" -eq 0 ]; then
        echo "[WARN] no StrainPhlAn result files found under ${SP_RESULT}" >&2
      fi
    done
    shopt -u nullglob

    echo "[OK] StrainPhlAn finished for ${#CLADES[@]} clade(s)"
  >>>

  output {
    File        print_clades_only_tsv   = "print_clades_only.tsv"
    Array[File] strainphlan_best_tree   = glob("*bestTree*.StrainPhlAn4.tre")
    Array[File] strainphlan_mutation    = glob("*.mutation")
    Array[File] strainphlan_polymorphic = glob("*.polymorphic")
    Array[File] strainphlan_info        = glob("*.strainphlan.info")
    Array[File] strainphlan_profile     = glob("*.strainphlan.profile.txt")
  }

  runtime {
    docker: docker_image
    cpu:    cpu
    memory: memory_gb + " GB"
    disks:  "local-disk " + disk_gb + " SSD"
  }
}


# Agent adapter only; the StrainPhlAn analysis task above is unchanged.
task CollectStrainPhlAnResults {
  input {
    File print_clades_only_tsv
    Array[File] result_files
    String docker_image
    Int disk_gb
  }

  command <<<
    set -euo pipefail
    mkdir -p strainphlan_results
    cp -- "~{print_clades_only_tsv}" strainphlan_results/print_clades_only.tsv
    while IFS= read -r result_file; do
      [[ -n "${result_file}" ]] || continue
      cp -- "${result_file}" "strainphlan_results/$(basename "${result_file}")"
    done < "~{write_lines(result_files)}"
    tar -czf strainphlan_results.tar.gz strainphlan_results
  >>>

  output {
    File results_archive = "strainphlan_results.tar.gz"
  }

  runtime {
    docker: docker_image
    cpu: 1
    memory: "2 GB"
    disks: "local-disk " + disk_gb + " SSD"
  }
}
