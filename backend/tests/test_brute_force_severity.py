"""White-box and black-box tests for detection.brute_force_severity.

White box: one test per independent path of the control flow graph (cyclomatic complexity 6).
Black box: equivalence partitioning and boundary value analysis with the default threshold of 5.
"""
import pytest

from app.detection import brute_force_severity

# ---------------------------------------------------------------- white box: basis paths
# Nodes: 1 threshold<1?  2 raise  3 failures<0?  4 raise  5 failures<t?  6 None
#        7 failures<2t?  8 MEDIUM  9 failures<4t?  10 HIGH  11 CRITICAL  12 exit
# V(G) = E - N + 2 = 16 - 12 + 2 = 6 = decisions (5) + 1


def test_path1_invalid_threshold():            # 1-2-12
    with pytest.raises(ValueError, match="threshold"):
        brute_force_severity(3, 0)


def test_path2_negative_failures():            # 1-3-4-12
    with pytest.raises(ValueError, match="negative"):
        brute_force_severity(-1, 5)


def test_path3_below_threshold():              # 1-3-5-6-12
    assert brute_force_severity(3, 5) is None


def test_path4_medium():                       # 1-3-5-7-8-12
    assert brute_force_severity(7, 5) == "MEDIUM"


def test_path5_high():                         # 1-3-5-7-9-10-12
    assert brute_force_severity(15, 5) == "HIGH"


def test_path6_critical():                     # 1-3-5-7-9-11-12
    assert brute_force_severity(25, 5) == "CRITICAL"


# ---------------------------------------------------------------- black box: equivalence classes
@pytest.mark.parametrize("failures, expected", [
    (2, None),          # EC2: 0..4   no alert
    (7, "MEDIUM"),      # EC3: 5..9
    (15, "HIGH"),       # EC4: 10..19
    (50, "CRITICAL"),   # EC5: >= 20
])
def test_valid_equivalence_classes(failures, expected):
    assert brute_force_severity(failures) == expected


@pytest.mark.parametrize("failures, threshold, error", [
    (-5, 5, ValueError),      # EC1: failures < 0
    (10, -3, ValueError),     # EC6: threshold < 1
    ("ten", 5, TypeError),    # EC7: failures not a number
])
def test_invalid_equivalence_classes(failures, threshold, error):
    with pytest.raises(error):
        brute_force_severity(failures, threshold)


# ---------------------------------------------------------------- black box: boundary values
@pytest.mark.parametrize("failures, expected", [
    (0, None), (1, None), (3, None), (4, None),            # min, min+1, max-1, max of 0..4
    (5, "MEDIUM"), (6, "MEDIUM"), (8, "MEDIUM"), (9, "MEDIUM"),
    (10, "HIGH"), (11, "HIGH"), (18, "HIGH"), (19, "HIGH"),
    (20, "CRITICAL"), (21, "CRITICAL"),                    # min, min+1 of >= 20 (no upper limit)
])
def test_failure_boundaries(failures, expected):
    assert brute_force_severity(failures, 5) == expected


def test_failure_below_minimum_boundary():
    with pytest.raises(ValueError):
        brute_force_severity(-1, 5)


@pytest.mark.parametrize("threshold, ok", [(0, False), (1, True), (2, True)])
def test_threshold_boundaries(threshold, ok):
    if ok:
        assert brute_force_severity(threshold, threshold) == "MEDIUM"
    else:
        with pytest.raises(ValueError):
            brute_force_severity(1, threshold)
