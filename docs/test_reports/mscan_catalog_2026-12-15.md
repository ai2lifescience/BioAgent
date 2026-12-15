# BioAgent and MSCAN · Pipeline coverage on 15 December 2026

**Public pipeline execution remains unverified.** The [original run](mscan_live_2026-12-15_678ee18d.md) completed eight jobs across four internal demos. It ran **0 of 23 public pipelines**. This follow-up checked every catalog entry in the live applications and rechecked the saved demo files. It submitted **zero new jobs** and made no new transfers.

[Filter all 28 entries](mscan_catalog_2026-12-15/index.html) · [Download the CSV](mscan_catalog_2026-12-15/coverage.csv) · [View the saved demo results](mscan_live_2026-12-15_678ee18d/index.html)

| Scope | Definitions | Shown in BioAgent | MSCAN Cromwell importers | Definitions run | Native result views |
|---|---:|---:|---:|---:|---|
| Public | 23 | 23 | 23 | 0 | Untested |
| Internal | 5 | 5 | 0 | 4 | 0 of 8 jobs |
| Total | 28 | 28 | 23 | 4 | No native chart verified |

The 24 unrun entries include the internal DNA analysis template. They involve high-risk biological analysis or steps that transfer directly to it, so I did not execute them with example data. Their execution, delivery, import and visualization outcomes remain **unknown**. The application independently marked one workflow as disabled by its safety policy.

## What the live catalogs showed

- **BioAgent** returned 28 unique IDs. All names and visibility fields matched the local definitions. Chrome displayed 27 “Available” badges and one policy restriction. The interface included all five internal templates. Availability describes configuration and does not establish a successful run.
- **MSCAN** advertised exactly one Cromwell importer for each public pipeline. Those 23 registrations use 18 distinct program keys. The Analysis Programs page displayed 20 cards, covering 19 distinct keys. Fifteen keys occurred in both sets.
- **Three public entries had no visible card with a matching key.** The growth rate card is hidden. The two quality control entries have no standalone match on this page. Four visible cards have keys outside the advertised importer set. A card represents a program in the catalog. This comparison cannot establish whether a result tab works or whether another page provides access.

| BioAgent catalog | MSCAN Analysis Programs |
|---|---|
| [![BioAgent pipeline names and badges](mscan_catalog_2026-12-15/bioagent-catalog.png)](mscan_catalog_2026-12-15/bioagent-catalog.png) | [![MSCAN program cards](mscan_catalog_2026-12-15/mscan-catalog.png)](mscan_catalog_2026-12-15/mscan-catalog.png) |

## Which saved results are still accessible

A fresh sign-in found all eight completed jobs and eight matching receipts in project **Review_678ee18d**. Downloads from both services matched the original SHA-256 values for **26 of 26 files** totaling 7,175 bytes. MSCAN's resource directory still returned HTTP 200 with application code 500 and a `run_seconds` error on **8 of 8 samples**. The separate attachment download service worked. The earlier test found no populated native result tabs for these formats.

Open [the saved Shell sample](http://localhost:8848/sample/metagenomic?sampleId=401f0d8ec0e7313d9be95d0f92e9e862&program=qc) on the machine running MSCAN with the same OAuth identity. Use **Download files** to inspect the attachments. In [BioAgent](http://localhost:8000/), **Overview · 678ee18d** contains the saved summary. The [original report](mscan_live_2026-12-15_678ee18d.md) links all eight samples.

[Per-sample checks](mscan_catalog_2026-12-15/retention.csv) · [Per-file hashes](mscan_catalog_2026-12-15/file_checks.csv) · [Original file hashes](mscan_live_2026-12-15_678ee18d/evidence/checksums.csv)

## Method and limits

The signed-in check ran from 16:55 to 16:57 in Asia/Shanghai. Chrome loaded the catalogs at 1440 × 1000 and 390 × 844 and reloaded the desktop view. Each entry was visible after scrolling, with its center unobstructed and its width inside the viewport. All 20 MSCAN card images loaded. The screenshots use a taller window to capture the entire catalog. No program was selected. The page comparison used each visible card's declared program key, falling back to its card key. It made no inference from similar names.

The connector advertised the same registrations before and after the check. Its heartbeat was less than two seconds old at both observations. The test left the application source, schema and saved results unchanged. A public pipeline would need a completed job, a matching MSCAN receipt, a successful native import and a reopened result view before it could count as verified end to end.

[Observation times, revisions and counts](mscan_catalog_2026-12-15/summary.json) · [Report checksums](mscan_catalog_2026-12-15/SHA256SUMS)
