from experiments.performance_evaluation import calculate_metrics


def test_metrics_are_calculated_from_supplied_measurements():
    rows = [
        {"participant_count": 10, "submission_time_s": 0.0, "confirmation_time_s": 1.0, "success": True, "storage_bytes": 1024},
        {"participant_count": 10, "submission_time_s": 0.5, "confirmation_time_s": 2.0, "success": True, "storage_bytes": 2048},
        {"participant_count": 10, "submission_time_s": 0.7, "confirmation_time_s": None, "success": False, "storage_bytes": 1024},
    ]
    result = calculate_metrics(rows)[0]
    assert result["transaction_count"] == 3
    assert result["successful_transactions"] == 2
    assert result["throughput_tps"] == 1.5
    assert result["smart_contract_efficiency_percent"] == 66.6667
    assert result["storage_bytes_total"] == 4096
