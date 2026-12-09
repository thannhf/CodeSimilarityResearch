from dataclasses import dataclass

from src.data.dataset_language_contract_validator import (
    DatasetLanguageContractConfig,
    DatasetLanguageContractValidator,
)


@dataclass
class Pair:
    pair_id: str
    sample_a_id: str
    sample_b_id: str
    language: str = "CPP"


def pair():
    return Pair("pair_1", "s1", "s2")


def test_language_aliases_normalize():
    assert DatasetLanguageContractValidator.normalize_language("cpp") == "CPP"
    assert DatasetLanguageContractValidator.normalize_language("C++") == "CPP"
    assert DatasetLanguageContractValidator.normalize_language("CXX") == "CPP"
    assert DatasetLanguageContractValidator.normalize_language("c") == "C"
    assert DatasetLanguageContractValidator.normalize_language("python") is None


def test_same_language_aliases_are_accepted():
    validator = DatasetLanguageContractValidator()
    samples = {"s1": {"language": "CPP"}, "s2": {"language": "cpp"}}
    assert validator.validate_pair(pair(), samples).issues == ()


def test_cross_language_pair_rejected():
    validator = DatasetLanguageContractValidator()
    samples = {"s1": {"language": "C"}, "s2": {"language": "CPP"}}
    ids = {issue.rule_id for issue in validator.validate_pair(pair(), samples).issues}
    assert "CONTRACT_CROSS_LANGUAGE_PAIR" in ids


def test_pair_language_must_match_endpoint_metadata():
    validator = DatasetLanguageContractValidator()
    pair_record = Pair("pair_1", "s1", "s2", language="C")
    samples = {"s1": {"language": "CPP"}, "s2": {"language": "CPP"}}

    ids = {
        issue.rule_id
        for issue in validator.validate_pair(pair_record, samples).issues
    }

    assert "CONTRACT_PAIR_LANGUAGE_MISMATCH" in ids


def test_missing_pair_language_fails_closed():
    validator = DatasetLanguageContractValidator()
    pair_record = Pair("pair_1", "s1", "s2", language=None)
    samples = {"s1": {"language": "C"}, "s2": {"language": "C"}}

    ids = {
        issue.rule_id
        for issue in validator.validate_pair(pair_record, samples).issues
    }

    assert "CONTRACT_PAIR_LANGUAGE_MISSING_OR_UNSUPPORTED" in ids


def test_missing_language_fails_closed():
    validator = DatasetLanguageContractValidator()
    samples = {"s1": {"language": "C"}, "s2": {}}
    ids = {issue.rule_id for issue in validator.validate_pair(pair(), samples).issues}
    assert "CONTRACT_LANGUAGE_MISSING_OR_UNSUPPORTED" in ids


def test_configured_dataset_language_is_enforced():
    validator = DatasetLanguageContractValidator(
        DatasetLanguageContractConfig(dataset_name="poj104", expected_language="cpp")
    )
    samples = {"s1": {"language": "C"}, "s2": {"language": "CPP"}}
    ids = {issue.rule_id for issue in validator.validate_pair(pair(), samples).issues}
    assert "CONTRACT_LANGUAGE_DATASET_MISMATCH" in ids
    assert "CONTRACT_CROSS_LANGUAGE_PAIR" in ids


def test_disjoint_dataset_memberships_rejected():
    validator = DatasetLanguageContractValidator()
    samples = {
        "s1": {"language": "CPP", "dataset_name": "poj104"},
        "s2": {"language": "CPP", "dataset_name": "codenet"},
    }
    ids = {issue.rule_id for issue in validator.validate_pair(pair(), samples).issues}
    assert "CONTRACT_CROSS_DATASET_PAIR" in ids


def test_shared_membership_identity_is_allowed():
    validator = DatasetLanguageContractValidator(
        DatasetLanguageContractConfig(dataset_name="codenet_variant_pilot6")
    )
    pair_record = Pair("pair_1", "s1", "s2", language="C")
    samples = {
        "s1": {"language": "C", "dataset_name": ["codenet_pilot", "codenet_variant_pilot6"]},
        "s2": {"language": "C", "dataset_name": ["codenet_pilot", "codenet_variant_pilot6"]},
    }
    assert validator.validate_pair(pair_record, samples).issues == ()
