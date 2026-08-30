from typing import Dict, Any, List
from datetime import datetime


EXPECTED_SCHEMA = [
    "transaction_id",
    "customer_id",
    "amount",
    "transaction_date",
]


PIPELINE_STATE: Dict[str, Any] = {
    "status": "FAILED",
    "file_status": "RECEIVED",
    "processed": False,
    "reprocessed": False,
    "validated": False,
    "incident_id": "INC-001",
    "pipeline": "finance_etl",
}

EXECUTION_LOG: List[Dict[str, Any]] = []


def _log(action: str, status: str, message: str) -> None:
    EXECUTION_LOG.append(
        {
            "time": datetime.now().strftime("%H:%M:%S"),
            "action": action,
            "status": status,
            "message": message,
        }
    )


def reset_incident() -> Dict[str, Any]:
    """Reset the simulated incident to the original failed state."""
    PIPELINE_STATE.update(
        {
            "status": "FAILED",
            "file_status": "RECEIVED",
            "processed": False,
            "reprocessed": False,
            "validated": False,
        }
    )

    EXECUTION_LOG.clear()

    _log(
        "incident_reset",
        "SUCCESS",
        "Finance ETL incident initialized.",
    )

    return {
        "incident_id": PIPELINE_STATE["incident_id"],
        "pipeline": PIPELINE_STATE["pipeline"],
        "status": PIPELINE_STATE["status"],
    }


def inspect_logs() -> Dict[str, Any]:
    """Inspect finance ETL logs and identify the current pipeline failure."""
    result = {
        "pipeline": "finance_etl",
        "status": "FAILED",
        "error": "Schema validation failed for incoming file",
        "severity": "HIGH",
        "run_id": "run_001",
        "timestamp": datetime.now().isoformat(),
    }

    _log(
        "inspect_logs",
        "SUCCESS",
        "Pipeline logs inspected. Schema validation failure found.",
    )

    return result


def check_schema() -> Dict[str, Any]:
    """Compare the incoming finance file schema against the expected schema."""
    received_schema = [
        "transaction_id",
        "customer_id",
        "amount",
        "date",
    ]

    missing = [
        column
        for column in EXPECTED_SCHEMA
        if column not in received_schema
    ]

    unexpected = [
        column
        for column in received_schema
        if column not in EXPECTED_SCHEMA
    ]

    result = {
        "expected_schema": EXPECTED_SCHEMA,
        "received_schema": received_schema,
        "missing_columns": missing,
        "unexpected_columns": unexpected,
        "schema_valid": len(missing) == 0 and len(unexpected) == 0,
    }

    _log(
        "check_schema",
        "SUCCESS",
        (
            f"Schema mismatch detected. "
            f"Missing={missing}, Unexpected={unexpected}"
        ),
    )

    return result


def quarantine_file() -> Dict[str, Any]:
    """Quarantine the failed input file so unsafe data is not processed."""
    if PIPELINE_STATE["file_status"] == "QUARANTINED":
        result = {
            "action": "quarantine_file",
            "status": "ALREADY_DONE",
            "file_status": "QUARANTINED",
        }
        _log(
            "quarantine_file",
            "ALREADY_DONE",
            "Input file was already quarantined.",
        )
        return result

    PIPELINE_STATE["file_status"] = "QUARANTINED"

    result = {
        "action": "quarantine_file",
        "status": "SUCCESS",
        "file": "finance_bad.csv",
        "reason": "schema_mismatch",
        "file_status": "QUARANTINED",
    }

    _log(
        "quarantine_file",
        "SUCCESS",
        "Bad input file quarantined.",
    )

    return result


def reprocess_pipeline() -> Dict[str, Any]:
    """Simulate correcting the schema mapping and reprocessing the pipeline."""
    if PIPELINE_STATE["file_status"] != "QUARANTINED":
        result = {
            "action": "reprocess_pipeline",
            "status": "BLOCKED",
            "reason": "File must be quarantined before reprocessing.",
        }

        _log(
            "reprocess_pipeline",
            "BLOCKED",
            "Reprocessing blocked because file was not quarantined.",
        )

        return result

    PIPELINE_STATE["reprocessed"] = True
    PIPELINE_STATE["processed"] = True

    result = {
        "action": "reprocess_pipeline",
        "status": "SUCCESS",
        "records_processed": 1250,
        "mapping_applied": {
            "date": "transaction_date",
        },
    }

    _log(
        "reprocess_pipeline",
        "SUCCESS",
        "Schema mapping applied and pipeline reprocessed.",
    )

    return result


def validate_output() -> Dict[str, Any]:
    """Validate the output dataset after pipeline recovery."""
    if not PIPELINE_STATE["reprocessed"]:
        result = {
            "action": "validate_output",
            "status": "BLOCKED",
            "reason": "Pipeline has not been successfully reprocessed.",
        }

        _log(
            "validate_output",
            "BLOCKED",
            "Validation blocked because reprocessing has not completed.",
        )

        return result

    PIPELINE_STATE["validated"] = True
    PIPELINE_STATE["status"] = "RECOVERED"

    result = {
        "action": "validate_output",
        "status": "SUCCESS",
        "records_processed": 1250,
        "invalid_records": 0,
        "duplicate_records": 0,
        "validation_passed": True,
        "pipeline_status": "RECOVERED",
    }

    _log(
        "validate_output",
        "SUCCESS",
        "Output validation passed. Incident recovered.",
    )

    return result


def get_execution_state() -> Dict[str, Any]:
    """Return the current incident state and complete agent execution timeline."""
    return {
        "pipeline_state": PIPELINE_STATE.copy(),
        "execution_log": list(EXECUTION_LOG),
    }
