2.0.4B Semantic Evidence Binding Remediation

Files:
  src/data/pair_semantic_validator.py       PATCH TARGET
  tests/test_pair_semantic_validator.py     PATCH TARGET / REGRESSION TESTS
  src/data/pair_validation_models.py       STANDALONE TEST SUPPORT ONLY

Do not replace the project's pair_validation_models.py: it was not changed by this remediation.


Required screening evidence schema (negative pairs):
  pair_id
  sample_a_id
  sample_b_id
  method
  version
  score (finite numeric; booleans rejected)
  threshold (finite numeric; booleans rejected)
  comparison (one of <=, <, >=, >, ==)
  outcome (PASS or FAIL, consistent with score/threshold/comparison)
  status (execution status; must be successful)

Evidence is looked up by canonical endpoint tuple only. pair_id-keyed fallback is removed.\n
Method/version approval is explicit and fail-closed. Configure the validator with:

  PairSemanticValidationConfig(approved_screening_versions={
      "token_similarity": frozenset({"<verified-version-from-your-artifact>"})
  })

Replace the example method/version only with values verified from the actual screening artifacts.
An empty allowlist intentionally makes screening evidence fail closed.


Test instructions in the repository:
  python -m pytest tests/test_pair_semantic_validator.py -v


Note:
These 45 tests were run in an isolated package assembled from the pasted validator,
validation models, and the new tests. The project repo and its downstream screening
artifacts were not available for direct integration testing. Full 2.0.4B acceptance
requires checking/migrating the real screening evidence schema and configuring the
verified method/version allowlist in the integration call site.
