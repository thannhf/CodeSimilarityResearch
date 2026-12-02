# import pytest

# from src.data.pair_semantic_validator import PairSemanticValidator
# from src.data.pair_validation_models import PairValidationStatus


# SAMPLES = {
#     "orig_001": {
#         "sample_id": "orig_001",
#         "source_id": "orig_001",
#         "problem_id": "1",
#         "split": "train",
#     },
#     "variant_001": {
#         "sample_id": "variant_001",
#         "original_sample_id": "orig_001",
#         "problem_id": "1",
#         "split": "train",
#     },
#     "orig_002": {
#         "sample_id": "orig_002",
#         "source_id": "orig_002",
#         "problem_id": "2",
#         "split": "train",
#     },
#     "orig_003": {
#         "sample_id": "orig_003",
#         "source_id": "orig_003",
#         "problem_id": "3",
#         "split": "train",
#     },
# }

# VARIANTS = {
#     "variant_001": {
#         "variant_id": "variant_001",
#         "original_sample_id": "orig_001",
#         "transformation_type": "whitespace",
#         "validation_status": "PASS",
#     }
# }

# SCREENING = {
#     ("orig_001", "orig_002"): {
#         "status": "PASS",
#         "method": "token_similarity",
#     }
# }

# DUPLICATE_GROUPS = {
#     "orig_001": "dup_001",
#     "orig_003": "dup_001",
# }


# def make_positive(**overrides):
#     pair = {
#         "pair_id": "positive_001",
#         "sample_a_id": "orig_001",
#         "sample_b_id": "variant_001",
#         "label": 1,
#         "pair_type": "positive",
#         "split": "train",
#     }
#     pair.update(overrides)
#     return pair


# def make_negative(**overrides):
#     pair = {
#         "pair_id": "negative_001",
#         "sample_a_id": "orig_001",
#         "sample_b_id": "orig_002",
#         "label": 0,
#         "pair_type": "negative",
#         "split": "train",
#     }
#     pair.update(overrides)
#     return pair


# @pytest.fixture
# def validator():
#     return PairSemanticValidator()


# # =========================
# # Positive tests
# # =========================

# def test_valid_positive_passes(validator):
#     result = validator.validate_pair(
#         make_positive(),
#         SAMPLES,
#         VARIANTS,
#     )

#     assert result.status == PairValidationStatus.PASS


# def test_positive_requires_one_original_and_one_variant(validator):
#     pair = make_positive(
#         sample_b_id="orig_002",
#     )

#     result = validator.validate_pair(
#         pair,
#         SAMPLES,
#         VARIANTS,
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "POSITIVE_ORIGINAL_VARIANT_ROLE"
#         for issue in result.issues
#     )


# def test_positive_requires_variant_record(validator):
#     result = validator.validate_pair(
#         make_positive(),
#         SAMPLES,
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "POSITIVE_VARIANT_RECORD_MISSING"
#         for issue in result.issues
#     )


# def test_positive_original_lineage_mismatch(validator):
#     altered_samples = {
#         **SAMPLES,
#         "variant_001": {
#             **SAMPLES["variant_001"],
#             "original_sample_id": "orig_002",
#         },
#     }

#     result = validator.validate_pair(
#         make_positive(),
#         altered_samples,
#         VARIANTS,
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "POSITIVE_LINEAGE_MISMATCH"
#         for issue in result.issues
#     )


# def test_positive_rejects_unapproved_transformation(validator):
#     variants = {
#         "variant_001": {
#             **VARIANTS["variant_001"],
#             "transformation_type": "unknown_transform",
#         }
#     }

#     result = validator.validate_pair(
#         make_positive(),
#         SAMPLES,
#         variants,
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "POSITIVE_TRANSFORMATION_UNAPPROVED"
#         for issue in result.issues
#     )


# def test_positive_requires_variant_validation_pass(validator):
#     variants = {
#         "variant_001": {
#             **VARIANTS["variant_001"],
#             "validation_status": "FAIL",
#         }
#     }

#     result = validator.validate_pair(
#         make_positive(),
#         SAMPLES,
#         variants,
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "POSITIVE_VARIANT_VALIDATION_FAILED"
#         for issue in result.issues
#     )


# # =========================
# # Negative tests
# # =========================

# def test_valid_negative_passes(validator):
#     result = validator.validate_pair(
#         make_negative(),
#         SAMPLES,
#         VARIANTS,
#         SCREENING,
#         {},
#     )

#     assert result.status == PairValidationStatus.PASS


# def test_negative_rejects_variant_endpoint(validator):
#     pair = make_negative(
#         sample_b_id="variant_001",
#     )

#     result = validator.validate_pair(
#         pair,
#         SAMPLES,
#         VARIANTS,
#         {},
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_VARIANT_ENDPOINT"
#         for issue in result.issues
#     )


# def test_negative_rejects_same_problem(validator):
#     samples = {
#         **SAMPLES,
#         "orig_002": {
#             **SAMPLES["orig_002"],
#             "problem_id": "1",
#         },
#     }

#     result = validator.validate_pair(
#         make_negative(),
#         samples,
#         VARIANTS,
#         SCREENING,
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_SAME_PROBLEM"
#         for issue in result.issues
#     )


# def test_negative_rejects_same_lineage(validator):
#     samples = {
#         **SAMPLES,
#         "orig_002": {
#             **SAMPLES["orig_002"],
#             "source_id": "orig_001",
#         },
#     }

#     result = validator.validate_pair(
#         make_negative(),
#         samples,
#         VARIANTS,
#         SCREENING,
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_SAME_LINEAGE"
#         for issue in result.issues
#     )


# def test_negative_rejects_known_duplicate_group(validator):
#     pair = make_negative(
#         sample_a_id="orig_001",
#         sample_b_id="orig_003",
#     )

#     result = validator.validate_pair(
#         pair,
#         SAMPLES,
#         VARIANTS,
#         {},
#         DUPLICATE_GROUPS,
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_KNOWN_DUPLICATE"
#         for issue in result.issues
#     )


# def test_negative_requires_screening_record(validator):
#     result = validator.validate_pair(
#         make_negative(),
#         SAMPLES,
#         VARIANTS,
#         {},
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_SCREENING_RECORD_MISSING"
#         for issue in result.issues
#     )


# def test_negative_rejects_failed_screening(validator):
#     failed_screening = {
#         ("orig_001", "orig_002"): {
#             "status": "FAIL",
#             "method": "token_similarity",
#         }
#     }

#     result = validator.validate_pair(
#         make_negative(),
#         SAMPLES,
#         VARIANTS,
#         failed_screening,
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_SCREENING_NOT_PASSED"
#         for issue in result.issues
#     )


# def test_negative_requires_screening_method(validator):
#     screening_without_method = {
#         ("orig_001", "orig_002"): {
#             "status": "PASS",
#         }
#     }

#     result = validator.validate_pair(
#         make_negative(),
#         SAMPLES,
#         VARIANTS,
#         screening_without_method,
#         {},
#     )

#     assert result.status == PairValidationStatus.FAIL
#     assert any(
#         issue.rule_id == "NEGATIVE_SCREENING_METHOD_MISSING"
#         for issue in result.issues
#     )


# # =========================
# # Batch
# # =========================

# def test_batch_semantic_validation(validator):
#     pairs = [
#         make_positive(pair_id="pair_001"),
#         make_negative(pair_id="pair_002"),
#         make_negative(
#             pair_id="pair_003",
#             sample_b_id="orig_003",
#         ),
#     ]

#     screening = {
#         **SCREENING,
#         ("orig_001", "orig_003"): {
#             "status": "PASS",
#             "method": "token_similarity",
#         },
#     }

#     report = validator.validate_batch(
#         pairs,
#         SAMPLES,
#         VARIANTS,
#         screening,
#         DUPLICATE_GROUPS,
#     )

#     assert report.total_pair_count == 3
#     assert report.invalid_pair_count == 1
#     assert report.status == PairValidationStatus.FAIL

import math
import pytest
from src.data.pair_semantic_validator import PairSemanticValidator, PairSemanticValidationConfig
from src.data.pair_validation_models import PairValidationStatus


SAMPLES = {
    "orig_001":{"sample_id":"orig_001","source_id":"lineage_001","problem_id":"1","split":"train"},
    "variant_001":{"sample_id":"variant_001","source_id":"lineage_001","original_sample_id":"orig_001","problem_id":"1","split":"train"},
    "orig_002":{"sample_id":"orig_002","source_id":"lineage_002","problem_id":"2","split":"train"},
    "orig_003":{"sample_id":"orig_003","source_id":"lineage_003","problem_id":"3","split":"train"},
}
VARIANTS={"variant_001":{"variant_id":"variant_001","original_sample_id":"orig_001","transformation_type":"whitespace","validation_status":"PASS"}}
DUPLICATE_GROUPS={"orig_001":"dup_001","orig_003":"dup_001"}
def evidence(pair_id="negative_001", a="orig_001", b="orig_002", **overrides):
    record={"pair_id":pair_id,"sample_a_id":a,"sample_b_id":b,"method":"token_similarity","version":"1.0","score":0.12,"threshold":0.2,"comparison":"<=","outcome":"PASS","status":"PASS"}
    record.update(overrides)
    return record
SCREENING={("orig_001","orig_002"):evidence()}
def make_positive(**kw):
    p={"pair_id":"positive_001","sample_a_id":"orig_001","sample_b_id":"variant_001","label":1,"pair_type":"positive","split":"train"};p.update(kw);return p
def make_negative(**kw):
    p={"pair_id":"negative_001","sample_a_id":"orig_001","sample_b_id":"orig_002","label":0,"pair_type":"negative","split":"train"};p.update(kw);return p
@pytest.fixture
def validator():
    return PairSemanticValidator(PairSemanticValidationConfig(approved_screening_versions={"token_similarity":frozenset({"1.0"})}))
def issues(result): return {i.rule_id for i in result.issues}
# Positive rule regression coverage
@pytest.mark.parametrize("pair,variants,rule",[
 (make_positive(sample_b_id="orig_002"),VARIANTS,"POSITIVE_ORIGINAL_VARIANT_ROLE"),
 (make_positive(),{},"POSITIVE_VARIANT_RECORD_MISSING"),
 (make_positive(),{**VARIANTS,"variant_001":{**VARIANTS["variant_001"],"transformation_type":"unapproved"}},"POSITIVE_TRANSFORMATION_UNAPPROVED"),
 (make_positive(),{**VARIANTS,"variant_001":{**VARIANTS["variant_001"],"validation_status":"FAIL"}},"POSITIVE_VARIANT_VALIDATION_FAILED"),
])
def test_positive_rejections(validator,pair,variants,rule):
    assert rule in issues(validator.validate_pair(pair,SAMPLES,variants))
def test_positive_passes(validator):
    assert validator.validate_pair(make_positive(),SAMPLES,VARIANTS).status == PairValidationStatus.PASS
def test_positive_lineage_mismatch(validator):
    s={**SAMPLES,"variant_001":{**SAMPLES["variant_001"],"source_id":"lineage_002"}}
    assert "POSITIVE_LINEAGE_MISMATCH" in issues(validator.validate_pair(make_positive(),s,VARIANTS))
def test_positive_requires_explicit_variant_source_id(validator):
    samples={**SAMPLES,"variant_001":{**SAMPLES["variant_001"]}}
    samples["variant_001"].pop("source_id")
    assert "POSITIVE_SOURCE_ID_MISSING" in issues(
        validator.validate_pair(make_positive(),samples,VARIANTS)
    )
def test_positive_split_mismatch_fails(validator):
    s={**SAMPLES,"variant_001":{**SAMPLES["variant_001"],"split":"test"}}
    assert "POSITIVE_SPLIT_MISMATCH" in issues(validator.validate_pair(make_positive(),s,VARIANTS))
# Negative semantic regression
@pytest.mark.parametrize("pair,rule",[
 (make_negative(sample_b_id="variant_001"),"NEGATIVE_VARIANT_ENDPOINT"),
 (make_negative(sample_b_id="orig_003"),"NEGATIVE_KNOWN_DUPLICATE"),
])
def test_negative_rejects_semantic_invalidity(validator,pair,rule):
    screen={("orig_001",pair["sample_b_id"]):evidence(b=pair["sample_b_id"]) }
    assert rule in issues(validator.validate_pair(pair,SAMPLES,VARIANTS,screen,DUPLICATE_GROUPS))
def test_negative_passes_with_bound_screening_evidence(validator):
    assert validator.validate_pair(make_negative(),SAMPLES,VARIANTS,SCREENING,{}).status == PairValidationStatus.PASS
# Binding: evidence cannot be reused for another pair
@pytest.mark.parametrize("field,value,rule",[
 ("pair_id","negative_999","NEGATIVE_SCREENING_PAIR_ID_MISMATCH"),
 ("sample_a_id","orig_002","NEGATIVE_SCREENING_ENDPOINT_MISMATCH"),
 ("sample_b_id","orig_003","NEGATIVE_SCREENING_ENDPOINT_MISMATCH"),
])
def test_evidence_wrong_binding_rejected(validator,field,value,rule):
    ev=evidence(**{field:value})
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):ev},{})
    assert rule in issues(result)
def test_evidence_swapped_endpoints_is_valid_canonical_binding(validator):
    ev=evidence(a="orig_002",b="orig_001")
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):ev},{})
    assert result.status == PairValidationStatus.PASS
def test_pairid_only_fallback_is_not_used(validator):
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{"negative_001":evidence()},{})
    assert "NEGATIVE_SCREENING_RECORD_MISSING" in issues(result)
# Required schema and malformed values
@pytest.mark.parametrize("field,rule",[
 ("method","NEGATIVE_SCREENING_METHOD_MISSING"),
 ("version","NEGATIVE_SCREENING_VERSION_MISSING"),
 ("score","NEGATIVE_SCREENING_NUMERIC_INVALID"),
 ("threshold","NEGATIVE_SCREENING_NUMERIC_INVALID"),
 ("comparison","NEGATIVE_SCREENING_COMPARISON_INVALID"),
 ("outcome","NEGATIVE_SCREENING_OUTCOME_INVALID"),
 (("pair_id"),"NEGATIVE_SCREENING_PAIR_ID_MISMATCH"),
])
def test_missing_evidence_field_fails(validator,field,rule):
    ev=evidence();ev.pop(field,None)
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):ev},{})
    assert rule in issues(result)
@pytest.mark.parametrize("value",[True,float("nan"),float("inf"),"0.2",None])
def test_nonfinite_or_non_numeric_score_rejected(validator,value):
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):evidence(score=value)},{})
    assert "NEGATIVE_SCREENING_NUMERIC_INVALID" in issues(result)
def test_stale_method_version_rejected(validator):
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):evidence(version="0.9")},{})
    assert "NEGATIVE_SCREENING_VERSION_STALE" in issues(result)
def test_unconfigured_method_fails_closed(validator):
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):evidence(method="other_method")},{})
    assert "NEGATIVE_SCREENING_METHOD_UNAPPROVED" in issues(result)
@pytest.mark.parametrize("score,threshold,comparison,outcome,rule",[
 (0.4,0.2,"<=","PASS","NEGATIVE_SCREENING_OUTCOME_INCONSISTENT"),
 (0.4,0.2,"<=","FAIL","NEGATIVE_SCREENING_REJECTED"),
 (0.1,0.2,"<=","FAIL","NEGATIVE_SCREENING_OUTCOME_INCONSISTENT"),
])
def test_score_threshold_outcome_consistency(validator,score,threshold,comparison,outcome,rule):
    ev=evidence(score=score,threshold=threshold,comparison=comparison,outcome=outcome)
    assert rule in issues(validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):ev},{}))
def test_evidence_execution_status_fail_rejected(validator):
    ev=evidence(status="FAIL")
    assert "NEGATIVE_SCREENING_NOT_PASSED" in issues(validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):ev},{}))
# Fail-closed malformed pair/sample/split metadata
@pytest.mark.parametrize("pair,rule",[
 (make_negative(sample_a_id=None),"SEMANTIC_ENDPOINT_INVALID"),
 (make_negative(pair_id=""),"SEMANTIC_PAIR_ID_INVALID"),
 (make_negative(label=1),"SEMANTIC_LABEL_TYPE_MISMATCH"),
])
def test_pair_header_invalid_rejected(validator,pair,rule):
    assert rule in issues(validator.validate_pair(pair,SAMPLES,VARIANTS,SCREENING,{}))
def test_missing_endpoint_sample_fails_closed(validator):
    assert "NEGATIVE_SAMPLE_MISSING" in issues(validator.validate_pair(make_negative(sample_b_id="missing"),SAMPLES,VARIANTS,{},{}))
def test_missing_problem_metadata_rejected(validator):
    s={**SAMPLES,"orig_002":{**SAMPLES["orig_002"],"problem_id":None}}
    assert "NEGATIVE_PROBLEM_ID_MISSING" in issues(validator.validate_pair(make_negative(),s,VARIANTS,SCREENING,{}))
def test_missing_split_metadata_rejected(validator):
    s={**SAMPLES,"orig_002":{**SAMPLES["orig_002"],"split":None}}
    assert "NEGATIVE_SPLIT_MISSING" in issues(validator.validate_pair(make_negative(),s,VARIANTS,SCREENING,{}))
def test_batch_duplicate_pairid_reported(validator):
    report=validator.validate_batch([make_negative(),make_negative()],SAMPLES,VARIANTS,SCREENING,{})
    assert report.status == PairValidationStatus.FAIL
    assert any("SEMANTIC_DUPLICATE_PAIR_ID" in issues(r) for r in report.pair_results)

def test_boolean_label_rejected(validator):
    result = validator.validate_pair(make_positive(label=True), SAMPLES, VARIANTS)
    assert "SEMANTIC_LABEL_TYPE_MISMATCH" in issues(result)

@pytest.mark.parametrize("field,value",[("threshold",float("nan")),("threshold",float("-inf")),("score",False)])
def test_invalid_numeric_threshold_or_boolean_score_fails(validator,field,value):
    ev=evidence(**{field:value})
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):ev},{})
    assert "NEGATIVE_SCREENING_NUMERIC_INVALID" in issues(result)

def test_non_mapping_screening_evidence_rejected(validator):
    result=validator.validate_pair(make_negative(),SAMPLES,VARIANTS,{("orig_001","orig_002"):"PASS"},{})
    assert "NEGATIVE_SCREENING_MALFORMED" in issues(result)
