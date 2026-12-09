from app.evaluate import score


def test_retrieval_and_answer_accuracy():
    summary = score()
    assert summary["total"] >= 20
    failures = [
        f"{row['id']}: {row['debug'] or row['cited']}"
        for row in summary["failures"]
    ]
    assert summary["retrieval_accuracy"] == 1.0, failures
    assert summary["answer_accuracy"] == 1.0, failures
