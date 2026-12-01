import pytest

from sydix.evaluation import evaluate_predictions


def test_evaluation_metrics():
    report = evaluate_predictions(
        expected=[True, True, False, False],
        predicted=[True, False, True, False],
    )

    assert report.sample_count == 4
    assert report.result.true_positive == 1
    assert report.result.false_positive == 1
    assert report.result.true_negative == 1
    assert report.result.false_negative == 1
    assert report.result.accuracy == 0.5
    assert report.result.precision == 0.5
    assert report.result.recall == 0.5
    assert report.result.f1 == 0.5


def test_evaluation_rejects_different_lengths():
    with pytest.raises(ValueError, match="same number"):
        evaluate_predictions([True], [])
