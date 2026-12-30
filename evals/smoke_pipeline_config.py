"""Regression checks for compact manifests and optional native workflow files."""
from __future__ import annotations

from dataclasses import replace
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from tools.infrastructure.pipeline_engine.engine.config import load_pipeline_config, write_runtime_config
from tools.infrastructure.pipeline_engine.engine.runner import prepare_pipeline_context
from tools.infrastructure.pipeline_engine.engine.types import PipelineContext
from tools.infrastructure.pipeline_engine.engine.wdl import write_wdl_inputs, write_wdl_options
from tools.infrastructure.pipeline_engine import service


class PipelineConfigChecks(unittest.TestCase):
    def setUp(self) -> None:
        temporary = TemporaryDirectory(prefix="agent-config-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def manifest(self, values: dict) -> None:
        (self.root / "runner.yaml").write_text(yaml.safe_dump(values), encoding="utf-8")

    def test_manifest_only(self) -> None:
        self.manifest({"params": {"min_length": 12}, "defaults": {"label": "demo"}})
        config, source = load_pipeline_config(self.root)
        self.assertEqual(config, {"params": {"min_length": 12}, "label": "demo"})
        self.assertEqual(source, self.root / "runner.yaml")

    def test_native_config_merge_precedence(self) -> None:
        native = self.root / "config.yaml"
        native.write_text(yaml.safe_dump({
            "params": {"min_length": 4, "native_only": True},
            "nested": {"retained": 1, "choice": "native"},
        }), encoding="utf-8")
        before = native.read_bytes()
        manifest = {
            "defaults": {"params": {"min_length": 8}, "nested": {"choice": "manifest"}},
            "params": {"min_length": 12},
        }
        self.manifest(manifest)
        config, source = load_pipeline_config(self.root)
        self.assertEqual(source, native)
        self.assertEqual(config["params"], {"min_length": 12, "native_only": True})
        self.assertEqual(config["nested"], {"retained": 1, "choice": "manifest"})
        self.assertEqual(native.read_bytes(), before)
        # Callers can mutate runtime values without changing the loaded manifest.
        config, _ = load_pipeline_config(self.root, manifest)
        config["nested"]["choice"] = "runtime"
        self.assertEqual(manifest["defaults"]["nested"]["choice"], "manifest")

    def test_wdl_presets_and_overrides_reach_engine_inputs(self) -> None:
        """Resolved presets must be submitted to miniwdl and Cromwell."""
        runner_config = {
            "engine": "wdl",
            "preset_param": "profile",
            "param_overrides": {
                "profile": {"wdl_key": "Greeting.profile"},
                "heading": {"wdl_key": "Greeting.heading"},
            },
            "presets": {
                "brief": {"Greeting.heading": "Hi", "Greeting.repeat": 1},
                "detailed": {"Greeting.heading": "Welcome", "Greeting.repeat": 3},
            },
        }
        native_config = {
            "Greeting.profile": "default",
            "Greeting.heading": "Hello",
            "Greeting.repeat": 2,
        }
        selected = self.root / "greeting.txt"
        selected.write_text("Hello world\n", encoding="utf-8")
        cases = (
            ({"profile": "detailed"}, {"Greeting.profile": "detailed", "Greeting.heading": "Welcome", "Greeting.repeat": 3}),
            ({"heading": "Custom greeting"}, {"Greeting.profile": "default", "Greeting.heading": "Custom greeting", "Greeting.repeat": 2}),
            ({"profile": "brief", "heading": "Custom greeting"}, {"Greeting.profile": "brief", "Greeting.heading": "Custom greeting", "Greeting.repeat": 1}),
        )
        for index, (overrides, expected) in enumerate(cases):
            with self.subTest(overrides=overrides):
                run_dir = self.root / f"run-{index}"
                run_dir.mkdir()
                context = PipelineContext(
                    pipeline_name="greeting_fixture",
                    pipeline_dir=self.root,
                    runner_config=runner_config,
                    runner_config_path=self.root / "runner.yaml",
                    raw_config=native_config,
                    raw_config_path=self.root / "inputs.json",
                    input_path=selected,
                    original_input_path=selected,
                    session_input_path=None,
                    input_staged=False,
                    artifact_dir=self.root,
                    stage_input=False,
                    config_overrides=overrides,
                    input_overrides={},
                    resolved_input_overrides={},
                    input_override_records=[],
                    run_dir=run_dir,
                    output_dir=run_dir / "output",
                    label="greeting",
                    timeout=10,
                )
                runtime_config = write_runtime_config(context)
                submitted = json.loads(write_wdl_inputs(context, runtime_config).read_text())
                self.assertEqual(submitted, expected)
                self.assertNotIn("run_dir", submitted)
                self.assertEqual(context.raw_config, native_config)

    def test_nested_template_params_support_presets_and_overrides(self) -> None:
        """Template params can remain nested while using the shared runner API."""
        runner_config = {
            "engine": "shell",
            "preset_param": "profile",
            "param_overrides": {
                "profile": {
                    "config_key": "params.profile",
                    "default": "standard",
                },
                "min_length": {
                    "config_key": "params.min_length",
                    "default": 12,
                },
                "uppercase": {
                    "config_key": "params.uppercase",
                    "default": False,
                },
            },
            "presets": {
                "standard": {
                    "params.min_length": 12,
                    "params.uppercase": False,
                },
                "strict": {
                    "params.min_length": 50,
                    "params.uppercase": True,
                },
            },
        }
        native_config = {"params": {"profile": "standard", "min_length": 4, "uppercase": False}}
        selected = self.root / "selected.txt"
        selected.write_text("ACGT\n", encoding="utf-8")
        context = PipelineContext(
            pipeline_name="nested_fixture",
            pipeline_dir=self.root,
            runner_config=runner_config,
            runner_config_path=self.root / "runner.yaml",
            raw_config=native_config,
            raw_config_path=self.root / "config.yaml",
            input_path=selected,
            original_input_path=selected,
            session_input_path=None,
            input_staged=False,
            artifact_dir=self.root,
            stage_input=False,
            config_overrides={"profile": "strict", "min_length": "64"},
            input_overrides={},
            resolved_input_overrides={},
            input_override_records=[],
            run_dir=self.root / "nested-run",
            output_dir=self.root / "nested-run" / "output",
            label="nested",
            timeout=10,
        )
        context.run_dir.mkdir()
        runtime_config = write_runtime_config(context)
        self.assertEqual(runtime_config.config["params"], {
            "profile": "strict",
            "min_length": 64,
            "uppercase": True,
        })

    def test_explicit_native_files(self) -> None:
        native = self.root / "inputs.json"
        native.write_text('{"Workflow.label": "native"}', encoding="utf-8")
        for key in ("config", "config_file", "config_path", "inputs_json", "inputs_file"):
            with self.subTest(key=key):
                self.manifest({key: "inputs.json", "defaults": {"Workflow.label": "override"}})
                config, source = load_pipeline_config(self.root)
                self.assertEqual(config, {"Workflow.label": "override"})
                self.assertEqual(source, native)
        self.assertEqual(json.loads(native.read_text()), {"Workflow.label": "native"})

    def test_invalid_config_rejected(self) -> None:
        for field in ("defaults", "params"):
            for value in (None, [], "invalid"):
                with self.subTest(field=field, value=value):
                    self.manifest({field: value})
                    with self.assertRaisesRegex(ValueError, "must be a mapping"):
                        load_pipeline_config(self.root)
        for key in ("config", "inputs_json"):
            self.manifest({key: "missing.json"})
            with self.assertRaises(FileNotFoundError):
                load_pipeline_config(self.root)
            self.manifest({key: "../outside.json"})
            with self.assertRaisesRegex(ValueError, "must stay inside"):
                load_pipeline_config(self.root)

    def test_alternate_primary_file_keeps_its_own_slot(self) -> None:
        source = self.root / "fixture.fasta"
        source.write_text("offline file fixture\n", encoding="utf-8")
        second = self.root / "second.fastq"
        second.touch()
        for name in ("bacterial_mlst_typing", "bacterial_serotype_typing"):
            with self.subTest(pipeline=name):
                args = {"pipeline_name": name, "artifact_dir": str(self.root / name)}
                context = prepare_pipeline_context(
                    **args, input_overrides={"assembly": str(source)}, stage_input=True,
                )
                self.assertEqual(context.original_input_path, source)
                self.assertEqual(context.input_path.read_bytes(), source.read_bytes())
                key = context.runner_config["inputs"]["assembly"]["wdl_key"]
                self.assertEqual(context.resolved_input_overrides, {key: context.input_path})
                with self.assertRaisesRegex(ValueError, "requires request input_path"):
                    prepare_pipeline_context(**args, input_overrides={"read2": str(second)})

    def test_mlst_fastq_uses_configured_database_for_selected_species(self) -> None:
        reads = self.root / "sample.fastq"
        reads.touch()
        context = prepare_pipeline_context(
            pipeline_name="bacterial_mlst_typing", artifact_dir=str(self.root),
            input_overrides={"read1": str(reads)},
            config_overrides={"species": "Escherichia_coli"},
        )
        self.assertNotIn("database_dir", context.runner_config["param_overrides"])
        runtime = write_runtime_config(context)
        inputs = json.loads(write_wdl_inputs(context, runtime).read_text())
        self.assertEqual(inputs["MlstTyping.species"], "Escherichia_coli")
        self.assertTrue(inputs["MlstTyping.database_dir"])
        self.assertEqual(inputs["MlstTyping.database_dir"], context.raw_config["MlstTyping.database_dir"])

    def test_wdl_native_files_preserved_during_runtime_generation(self) -> None:
        bundle = PROJECT_ROOT / "tools/runtime_tools/pipelines/template_wdl"
        before = {name: (bundle / name).read_bytes() for name in ("inputs.json", "options.json")}
        selected = self.root / "selected.fasta"
        selected.write_text(">synthetic\nACGT\n", encoding="utf-8")
        context = prepare_pipeline_context(
            pipeline_name="template_wdl", artifact_dir=str(self.root),
            input_overrides={"sequence": str(selected)},
        )
        inputs = json.loads(write_wdl_inputs(context).read_text())
        expected = json.loads(before["inputs.json"])
        expected["TemplateWdl.input_fasta"] = str(selected)
        self.assertEqual(inputs, expected)
        options_path = write_wdl_options(context)
        self.assertIsNotNone(options_path)
        options = json.loads(options_path.read_text())
        expected_options = json.loads(before["options.json"])
        expected_options["final_workflow_outputs_dir"] = str(context.run_dir / "output")
        self.assertEqual(options, expected_options)
        self.assertEqual(before, {name: (bundle / name).read_bytes() for name in before})

        # Neither native file is mandatory: WDL defaults can live in the manifest.
        manifest = {key: value for key, value in context.runner_config.items()
                    if key not in {"inputs_json", "options_json"}}
        manifest["defaults"] = {"TemplateWdl.label": "compact"}
        config, source = load_pipeline_config(self.root, manifest)
        optional = replace(context, runner_config=manifest, raw_config=config, raw_config_path=source)
        self.assertIsNone(write_wdl_options(optional))
        self.assertEqual(json.loads(write_wdl_inputs(optional).read_text()), {
            "TemplateWdl.label": "compact", "TemplateWdl.input_fasta": str(selected),
        })
        missing = replace(context, runner_config={**manifest, "options_json": "missing.json"})
        with self.assertRaises(FileNotFoundError):
            write_wdl_options(missing)

    def test_all_wdl_bundles_generate_s3_output_options(self) -> None:
        wdl_names = [
            entry["name"] for entry in service.catalog()
            if entry.get("engine") == "wdl"
        ]
        # Installed plugins determine catalog size; keep the baseline fixture
        # required without pinning the number of application workflows.
        self.assertIn("template_wdl", wdl_names)
        baseline = prepare_pipeline_context(
            pipeline_name="template_wdl", artifact_dir=str(self.root),
        )
        for name in wdl_names:
            with self.subTest(pipeline=name):
                # Options generation is independent of user input and reference
                # files, which deployment-specific bundles may not ship locally.
                directory, manifest, _ = service.definition(name)
                run_dir = self.root / name
                run_dir.mkdir()
                context = replace(
                    baseline,
                    pipeline_name=name,
                    pipeline_dir=directory,
                    runner_config=manifest,
                    run_dir=run_dir,
                    output_dir=run_dir,
                )
                options_path = write_wdl_options(
                    context,
                    output_storage_mount_prefix=(
                        "/data/versitygw/data/s3/cncb-web-server-mic/cromwell/outputs"
                    ),
                )
                self.assertIsNotNone(options_path)
                options = json.loads(options_path.read_text())
                self.assertEqual(
                    options["final_workflow_outputs_dir"],
                    "/data/versitygw/data/s3/cncb-web-server-mic/cromwell/outputs",
                )
                self.assertFalse(options["use_relative_output_paths"])

    def test_growth_requires_one_selected_assembly(self) -> None:
        (self.root / "reads.fastq").write_text("@test\nACGT\n+\nIIII\n", encoding="utf-8")
        (self.root / "ref.fna").write_text(">ref\nACGT\n", encoding="utf-8")
        reads = {"read1": "reads.fastq"}
        upload = {**reads, "assembly_fasta": "ref.fna"}
        selected = {"assembly_accession": "GCF_000000001.1"}
        for name, workflow in (
            ("metagenomic_growth_rate_Calculation", "StrainCoPTRV2"),
            ("metatranscriptome_growth_rate_Calculation", "StrainMTRAcV2"),
        ):
            with self.subTest(name=name):
                missing = service.plan(self.root, name, reads, {})
                self.assertEqual(missing["status"], "needs_parameters")
                self.assertEqual(missing["required_parameters"][0]["name"], "assembly_accession")
                self.assertEqual(missing["required_parameters"][0]["required_unless_input"], "assembly_fasta")
                self.assertNotIn("assembly_dir", missing["required_parameters"][0])
                with self.assertRaisesRegex(ValueError, "either"):
                    service.plan(self.root, name, upload, selected)
                for invalid in ("configured_coptr", "1234", "../genome", "GCA_123456789.1/other"):
                    with self.assertRaisesRegex(ValueError, "accession"):
                        service.plan(self.root, name, reads, {"assembly_accession": invalid})
                for files, params in ((reads, selected), (upload, {})):
                    plan = service.plan(self.root, name, files, params)["plan"]
                    self.assertEqual(plan["parameters"], params)
                    context = prepare_pipeline_context(
                        pipeline_name=name, artifact_dir=str(self.root),
                        input_overrides={k: str(self.root / v) for k, v in files.items()},
                        config_overrides=params,
                    )
                    runtime = write_runtime_config(context)
                    values = json.loads(write_wdl_inputs(context, runtime).read_text())
                    fasta = values[workflow + ".assembly_fasta"]
                    if params:
                        self.assertTrue(fasta.endswith("/GCF_000000001.1.fasta"))
                    else:
                        self.assertEqual(fasta, str(self.root / "ref.fna"))
                    self.assertEqual(values[workflow + ".fastq_r1"], str(self.root / "reads.fastq"))
                    self.assertFalse(any("coptr_index_dir" in k or "reference_set" in k for k in values))

    def test_species_or_assembly_respects_direct_default(self) -> None:
        from tools.infrastructure.pipeline_engine import dependency_graph

        name = "bacterial_mlst_typing"
        (self.root / "fixture.fastq").touch()
        (self.root / "fixture.fasta").touch()
        primary = {"read1": "fixture.fastq"}
        alternative = {"assembly": "fixture.fasta"}
        selected = {"species": "fixture"}
        for files, params in ((primary, selected), (alternative, {}), (alternative, selected), (primary, {})):
            with self.subTest(inputs=files, params=params):
                self.assertIn("plan_id", service.plan(self.root, name, files, params))
                step = {"id": "check", "pipeline": name, "inputs": files, "params": params}
                dependency_graph.build(self.root, [step], isolated=False, allow_single=True)
        for blank in ("", "   "):
            with self.subTest(blank=blank):
                params = {"species": blank}
                with self.assertRaisesRegex(ValueError, "species"):
                    service.plan(self.root, name, primary, params)
                step = {"id": "check", "pipeline": name, "inputs": primary, "params": params}
                with self.assertRaisesRegex(ValueError, "species"):
                    dependency_graph.build(self.root, [step], isolated=False, allow_single=True)

    def test_catalog_defaults_and_explicit_inputs(self) -> None:
        catalog = {item["name"]: item for item in service.catalog()}
        self.assertTrue(all("error" not in item for item in catalog.values()), catalog)
        self.assertEqual(
            catalog["template_shell"]["parameters"]["normalize_mode"]["default"],
            "whitespace",
        )
        for name in ("template_shell", "template_wdl"):
            result = service.plan(self.root, name, {}, {})
            self.assertEqual(result["status"], "needs_input")

    def test_wdl_backend_is_selected_at_plan_time(self) -> None:
        (self.root / "sequence.fasta").write_text(">synthetic\nACGT\n", encoding="utf-8")
        (self.root / "reads.fastq").write_text("@synthetic\nACGT\n+\nIIII\n", encoding="utf-8")
        for name, inputs in (
            ("template_wdl", {"sequence": "sequence.fasta"}),
            ("metagenomic_de_novo_assembly", {"read1": "reads.fastq"}),
        ):
            for url in (None, "", "  ", " http://192.168.164.39:39000/ "):
                with self.subTest(pipeline=name, url=url), patch.dict(os.environ, {}, clear=True):
                    remote = bool(url and url.strip())
                    # Obsolete selectors must not override the URL-based choice.
                    os.environ["AGENT_WDL_ENGINE"] = "local" if remote else "remote"
                    os.environ["WDL_ENGINE"] = "miniwdl" if remote else "cromwell"
                    if url is not None:
                        os.environ["CROMWELL_URL"] = url
                    plan = service.plan(self.root, name, inputs, {})["plan"]
                    self.assertEqual(plan["wdl_engine"], "cromwell" if remote else "miniwdl")
                    if remote:
                        self.assertEqual(plan["cromwell_url"], "http://192.168.164.39:39000")
                    else:
                        self.assertNotIn("cromwell_url", plan)

    def test_invalid_cromwell_url_is_rejected_before_saving_plan(self) -> None:
        (self.root / "sequence.fasta").write_text(">synthetic\nACGT\n", encoding="utf-8")
        for url in ("ftp://host", "http://", "http://host:invalid", "http://host:99999", "http://bad host"):
            with self.subTest(url=url), patch.dict(os.environ, {"CROMWELL_URL": url}, clear=True):
                with self.assertRaisesRegex(ValueError, "Cromwell URL"):
                    service.plan(self.root, "template_wdl", {"sequence": "sequence.fasta"}, {})
        self.assertEqual(service.JobStore(self.root).list(), [])

    def wdl_output_fixture(self) -> dict[str, str]:
        outputs = {}
        directory = self.root / "engine-results"
        directory.mkdir(exist_ok=True)
        for key, filename, contents in (
            ("report", "report.md", "# WDL fixture\n"),
            ("metrics", "metrics.json", '{"sequence_length": 4}'),
            ("normalized_fasta", "normalized.fasta", ">synthetic\nACGT\n"),
        ):
            path = directory / filename
            path.write_text(contents, encoding="utf-8")
            outputs[f"TemplateWdl.{key}"] = str(path)
        return outputs

    def test_saved_local_plan_stays_local_when_url_is_added(self) -> None:
        inputs = {"sequence": "sequence.fasta"}
        (self.root / inputs["sequence"]).write_text(">synthetic\nACGT\n", encoding="utf-8")
        output_map = self.wdl_output_fixture()

        def miniwdl_run(command, **kwargs):
            self.assertEqual(command[:2], ["miniwdl", "run"])
            Path(command[command.index("-o") + 1]).write_text(json.dumps({"outputs": output_map}))
            return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

        with patch.dict(os.environ, {}, clear=True):
            plan = service.plan(self.root, "template_wdl", inputs, {})
            record = service.JobStore(self.root).get(plan["plan_id"])
            os.environ["CROMWELL_URL"] = "http://changed.invalid:39000"
            with (
                patch("tools.infrastructure.pipeline_engine.engine.wdl.miniwdl_executable", return_value="miniwdl"),
                patch("tools.infrastructure.pipeline_engine.engine.wdl.subprocess.run", side_effect=miniwdl_run),
                patch("requests.post", side_effect=AssertionError("Local execution must not submit to Cromwell")),
            ):
                result = service.execute_engine(self.root, record)
        self.assertEqual(result["wdl_engine"], "miniwdl")
        self.assertEqual(result["metrics"]["sequence_length"], 4)
        self.assertTrue(all(item.get("sha256") for item in result["output_records"]))

    def test_saved_remote_plan_keeps_endpoint_when_environment_changes(self) -> None:
        inputs = {"sequence": "sequence.fasta"}
        (self.root / inputs["sequence"]).write_text(">synthetic\nACGT\n", encoding="utf-8")
        output_map = self.wdl_output_fixture()
        endpoint = "http://planned.invalid:39000"
        for later_url in (None, "http://changed.invalid:39000"):
            with self.subTest(later_url=later_url), patch.dict(os.environ, {"CROMWELL_URL": endpoint}, clear=True):
                plan = service.plan(self.root, "template_wdl", inputs, {})
                record = service.JobStore(self.root).get(plan["plan_id"])
                os.environ.pop("CROMWELL_URL")
                if later_url:
                    os.environ["CROMWELL_URL"] = later_url
                with (
                    patch("requests.post", return_value=Mock(ok=True, json=lambda: {"id": "workflow-id", "status": "Succeeded"})) as post,
                    patch("requests.get", side_effect=[
                        Mock(ok=True, json=lambda: {"status": "Succeeded"}),
                        Mock(ok=True, json=lambda: {"outputs": output_map}),
                    ]) as get,
                    patch("tools.infrastructure.pipeline_engine.engine.wdl.miniwdl_executable", side_effect=AssertionError("Remote execution must not start miniwdl")),
                ):
                    result = service.execute_engine(self.root, record)
                self.assertEqual(post.call_args.args[0], f"{endpoint}/api/workflows/v1")
                self.assertEqual([call.args[0] for call in get.call_args_list], [
                    f"{endpoint}/api/workflows/v1/workflow-id/metadata",
                    f"{endpoint}/api/workflows/v1/workflow-id/outputs",
                ])
                self.assertEqual(result["wdl_engine"], "cromwell")
                self.assertEqual(result["cromwell_url"], endpoint)
                self.assertEqual(result["metrics"]["sequence_length"], 4)
                self.assertTrue(all(item.get("sha256") for item in result["output_records"]))

    def test_traceback_covid19_single_sequence_fasta_enforcement(self) -> None:
        from tools.infrastructure.pipeline_engine.engine.inputs import validate_input_path

        catalog_entries = {entry["name"]: entry for entry in service.catalog()}
        traceback_entry = catalog_entries["traceback_covid19"]
        query_spec = traceback_entry["inputs"]["query_fasta"]
        self.assertEqual(query_spec["min_records"], 1)
        self.assertEqual(query_spec["max_records"], 1)

        compact_entry = service._compact_catalog_entry(traceback_entry)
        self.assertEqual(compact_entry["inputs"]["query_fasta"]["min_records"], 1)
        self.assertEqual(compact_entry["inputs"]["query_fasta"]["max_records"], 1)

        single_fasta = (
            PROJECT_ROOT
            / "tools/runtime_tools/pipelines/traceback_covid19/data/input/sars-cov-2_1.fasta"
        )
        multi_fasta = (
            PROJECT_ROOT
            / "tools/runtime_tools/pipelines/traceback_covid19/data/input/query.fasta"
        )
        # Single-sequence FASTA passes validation
        validate_input_path(single_fasta, query_spec)

        # Multi-sequence FASTA fails with actionable message
        with self.assertRaises(ValueError) as multi_ctx:
            validate_input_path(multi_fasta, query_spec)
        self.assertIn("at most 1 sequence", str(multi_ctx.exception))

        # Gzipped single-sequence FASTA passes; gzipped multi-FASTA fails (when .fa.gz is accepted)
        gz_spec = {**query_spec, "accepts": [".fa.gz"]}
        gz_single = self.root / "single.fa.gz"
        with gzip.open(gz_single, "wt", encoding="utf-8") as handle:
            handle.write(">seq1\nACGTACGT\n")
        validate_input_path(gz_single, gz_spec)

        gz_multi = self.root / "multi.fa.gz"
        with gzip.open(gz_multi, "wt", encoding="utf-8") as handle:
            handle.write(">seq1\nACGT\n>seq2\nTGCA\n")
        with self.assertRaises(ValueError) as gz_ctx:
            validate_input_path(gz_multi, gz_spec)
        self.assertIn("at most 1 sequence", str(gz_ctx.exception))

        # Empty / 0-record FASTA fails min_records=1
        empty_fasta = self.root / "empty.fasta"
        empty_fasta.write_text("   \n", encoding="utf-8")
        with self.assertRaises(ValueError) as empty_ctx:
            validate_input_path(empty_fasta, query_spec)
        self.assertIn("at least 1 sequence", str(empty_ctx.exception))

        # service.plan also rejects multi-FASTA before creating a job record
        local_multi = self.root / "multi_query.fasta"
        local_multi.write_text(">seq1\nACGT\n>seq2\nTGCA\n", encoding="utf-8")
        with self.assertRaises(ValueError) as plan_ctx:
            service.plan(self.root, "traceback_covid19", {"query_fasta": "multi_query.fasta"}, {})
        self.assertIn("at most 1 sequence", str(plan_ctx.exception))


if __name__ == "__main__":
    unittest.main()
