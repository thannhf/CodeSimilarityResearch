# Unified Pipeline Configuration

`config/pair_generation_config.json` is the versioned pipeline configuration
shared by source splitting, variant generation, and pair-generation stages.
`schema_version` and the retained legacy `config_version` must match. The
current supported schema is `1.0.0`.

The configuration defines dataset/source paths, canonical `C` or `CPP`
language, selected `train`/`validation`/`test` splits, deterministic seed,
variant and pair quotas, transformations, language-specific compiler
profiles, validation/release policies, and output paths. Missing, unknown,
contradictory, or unsafe settings fail validation before a stage starts.

Run the variant CLI with the repository configuration:

```powershell
python -m src.data.variant_generation_cli
```

CLI values such as `--dataset-root`, `--language`, `--split`, `--seed`, and
output paths are explicit overrides; omitted values come from the config.
The CLI validates the dataset root and required metadata files before loading
samples or constructing a runner.

`UnifiedPipelineConfig.canonical_json` is deterministic JSON with sorted keys.
Its `fingerprint` is the lowercase SHA-256 digest of that canonical
serialization. Legacy pair configurations can be loaded only through the
explicit `from_legacy_pair_config` adapter, which supplies documented
defaults for unified settings and does not infer sample metadata.

## Stage artifact handoffs

The configured artifact manifest records artifact identity, absolute path,
SHA-256, schema version, producing stage, dataset identity, and pipeline
fingerprint. The current enforced dependency is:

1. `source_split` consumes the configured source metadata and publishes
   source splits, duplicate groups, and a split report.
2. `variant_generation` requires those registered source-split artifacts and
   the same source metadata before loading samples. It publishes variant
   sources, the registry, and a successful run report only after the stage
   reports success.

Artifacts are re-hashed and their declared CSV/JSON schemas are checked
before downstream use. Missing, changed, untracked, or incompatible artifacts
fail closed. Replacing source-split inputs invalidates downstream manifest
records without deleting files.

The current manifest contracts do not yet gate direct pair-generation
components or the separate CodeNet, pilot, and compile-audit runners; those
entry points must not be treated as verified consumers in this stage graph.
