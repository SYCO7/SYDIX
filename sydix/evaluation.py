from dataclasses import dataclass
from typing import Iterable


@dataclass
class EvaluationResult:
    accuracy: float
    precision: float
    recall: float
    f1: float
    true_positive: int
    false_positive: int
    true_negative: int
    false_negative: int


@dataclass
class EvaluationReport:
    result: EvaluationResult
    sample_count: int


def _safe_ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def evaluate_predictions(
    expected: Iterable[bool],
    predicted: Iterable[bool],
) -> EvaluationReport:
    expected_list = [bool(value) for value in expected]
    predicted_list = [bool(value) for value in predicted]
    if len(expected_list) != len(predicted_list):
        raise ValueError("expected and predicted lists must contain the same number of items")

    tp = sum(e and p for e, p in zip(expected_list, predicted_list))
    fp = sum(not e and p for e, p in zip(expected_list, predicted_list))
    tn = sum(not e and not p for e, p in zip(expected_list, predicted_list))
    fn = sum(e and not p for e, p in zip(expected_list, predicted_list))

    precision = _safe_ratio(tp, tp + fp)
    recall = _safe_ratio(tp, tp + fn)
    f1 = _safe_ratio(2 * precision * recall, precision + recall)
    accuracy = _safe_ratio(tp + tn, len(expected_list))
    return EvaluationReport(
        result=EvaluationResult(
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1=f1,
            true_positive=tp,
            false_positive=fp,
            true_negative=tn,
            false_negative=fn,
        ),
        sample_count=len(expected_list),
    )


async def evaluate_detector(
    detector,
    prompts: Iterable[str],
    responses: Iterable[str],
    expected: Iterable[bool],
) -> EvaluationReport:
    prompt_list = list(prompts)
    response_list = list(responses)
    expected_list = list(expected)
    if not (len(prompt_list) == len(response_list) == len(expected_list)):
        raise ValueError("prompts, responses, and expected lists must have the same length")

    predicted = []
    for prompt, response in zip(prompt_list, response_list):
        result = await detector.detect(prompt, response)
        predicted.append(result.flagged)
    return evaluate_predictions(expected_list, predicted)
