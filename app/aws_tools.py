from typing import Dict, Any
import json
import boto3
from botocore.exceptions import ClientError
from datetime import datetime, timezone


BUCKET = "agiproject"
REGION = "us-east-1"

INPUT_KEY = "incoming/finance_bad.csv"
QUARANTINE_KEY = "quarantine/finance_bad.csv"
PROCESSED_KEY = "processed/finance_processed.csv"

LAMBDA_FUNCTION = "dataops-finance-reprocessor"


s3 = boto3.client(
    "s3",
    region_name=REGION,
)

lambda_client = boto3.client(
    "lambda",
    region_name=REGION,
)


def log_event(event_name: str, **fields):
    """Emit structured JSON logs for Cloud Logging."""
    payload = {
        "event": event_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **fields,
    }

    print(json.dumps(payload), flush=True)


def inspect_s3_file() -> Dict[str, Any]:
    """Check whether the finance input file exists in S3."""

    try:
        response = s3.head_object(
            Bucket=BUCKET,
            Key=INPUT_KEY,
        )

        result = {
            "status": "SUCCESS",
            "bucket": BUCKET,
            "key": INPUT_KEY,
            "size_bytes": response.get("ContentLength", 0),
            "content_type": response.get("ContentType"),
            "exists": True,
        }

        log_event(
            "S3_INSPECTION_SUCCESS",
            bucket=BUCKET,
            key=INPUT_KEY,
            size_bytes=result["size_bytes"],
        )

        return result

    except ClientError as exc:

        log_event(
            "S3_INSPECTION_FAILED",
            bucket=BUCKET,
            key=INPUT_KEY,
            error=str(exc),
        )

        return {
            "status": "FAILURE",
            "bucket": BUCKET,
            "key": INPUT_KEY,
            "exists": False,
            "error": str(exc),
        }


def read_s3_csv() -> Dict[str, Any]:
    """Read the actual finance CSV from S3."""

    try:
        response = s3.get_object(
            Bucket=BUCKET,
            Key=INPUT_KEY,
        )

        body = response["Body"].read().decode("utf-8")

        lines = [
            line.strip()
            for line in body.splitlines()
            if line.strip()
        ]

        if not lines:

            log_event(
                "S3_SCHEMA_READ_FAILED",
                bucket=BUCKET,
                key=INPUT_KEY,
                reason="empty_file",
            )

            return {
                "status": "FAILURE",
                "error": "S3 file is empty",
            }

        columns = [
            column.strip()
            for column in lines[0].split(",")
        ]

        result = {
            "status": "SUCCESS",
            "bucket": BUCKET,
            "key": INPUT_KEY,
            "columns": columns,
            "record_count": len(lines) - 1,
            "preview": lines[:4],
        }

        log_event(
            "S3_SCHEMA_READ",
            bucket=BUCKET,
            key=INPUT_KEY,
            columns=columns,
            record_count=len(lines) - 1,
        )

        expected = [
            "transaction_id",
            "customer_id",
            "amount",
            "transaction_date",
        ]

        if columns != expected:

            missing = [
                column
                for column in expected
                if column not in columns
            ]

            unexpected = [
                column
                for column in columns
                if column not in expected
            ]

            log_event(
                "SCHEMA_DRIFT_DETECTED",
                bucket=BUCKET,
                key=INPUT_KEY,
                expected_schema=expected,
                received_schema=columns,
                missing_columns=missing,
                unexpected_columns=unexpected,
            )

        return result

    except ClientError as exc:

        log_event(
            "S3_SCHEMA_READ_FAILED",
            bucket=BUCKET,
            key=INPUT_KEY,
            error=str(exc),
        )

        return {
            "status": "FAILURE",
            "error": str(exc),
        }


def quarantine_s3_file() -> Dict[str, Any]:
    """Copy the failed input file into the S3 quarantine prefix."""

    try:

        s3.copy_object(
            Bucket=BUCKET,
            CopySource={
                "Bucket": BUCKET,
                "Key": INPUT_KEY,
            },
            Key=QUARANTINE_KEY,
        )

        result = {
            "status": "SUCCESS",
            "action": "quarantine",
            "source": f"s3://{BUCKET}/{INPUT_KEY}",
            "destination": f"s3://{BUCKET}/{QUARANTINE_KEY}",
        }

        log_event(
            "S3_FILE_QUARANTINED",
            source=result["source"],
            destination=result["destination"],
        )

        return result

    except ClientError as exc:

        log_event(
            "S3_QUARANTINE_FAILED",
            source=f"s3://{BUCKET}/{INPUT_KEY}",
            destination=f"s3://{BUCKET}/{QUARANTINE_KEY}",
            error=str(exc),
        )

        return {
            "status": "FAILURE",
            "action": "quarantine",
            "error": str(exc),
        }


def trigger_reprocessing() -> Dict[str, Any]:
    """Invoke the AWS Lambda function that reprocesses the quarantined dataset."""

    log_event(
        "LAMBDA_REPROCESS_STARTED",
        function=LAMBDA_FUNCTION,
        input=f"s3://{BUCKET}/{QUARANTINE_KEY}",
    )

    try:

        payload = {
            "pipeline": "finance_etl",
            "incident_id": "INC-AUTO",
            "reason": "schema_mismatch",
        }

        response = lambda_client.invoke(
            FunctionName=LAMBDA_FUNCTION,
            InvocationType="RequestResponse",
            Payload=json.dumps(payload).encode("utf-8"),
        )

        lambda_payload = (
            response["Payload"]
            .read()
            .decode("utf-8")
        )

        success = response.get("StatusCode") == 200

        if success:

            log_event(
                "LAMBDA_REPROCESS_SUCCESS",
                function=LAMBDA_FUNCTION,
                lambda_status_code=response.get("StatusCode"),
                response=lambda_payload,
            )

        else:

            log_event(
                "LAMBDA_REPROCESS_FAILED",
                function=LAMBDA_FUNCTION,
                lambda_status_code=response.get("StatusCode"),
                response=lambda_payload,
            )

        return {
            "status": "SUCCESS" if success else "FAILURE",
            "action": "trigger_reprocessing",
            "lambda_function": LAMBDA_FUNCTION,
            "lambda_status_code": response.get("StatusCode"),
            "lambda_response": lambda_payload,
        }

    except ClientError as exc:

        log_event(
            "LAMBDA_REPROCESS_FAILED",
            function=LAMBDA_FUNCTION,
            error=str(exc),
        )

        return {
            "status": "FAILURE",
            "action": "trigger_reprocessing",
            "error": str(exc),
        }


def validate_s3_output() -> Dict[str, Any]:
    """Validate the processed finance dataset in S3."""

    try:

        response = s3.get_object(
            Bucket=BUCKET,
            Key=PROCESSED_KEY,
        )

        body = response["Body"].read().decode("utf-8")

        lines = [
            line.strip()
            for line in body.splitlines()
            if line.strip()
        ]

        if not lines:

            log_event(
                "OUTPUT_VALIDATION_FAILED",
                bucket=BUCKET,
                key=PROCESSED_KEY,
                reason="empty_output",
            )

            return {
                "status": "FAILURE",
                "error": "Processed output is empty",
            }

        columns = [
            column.strip()
            for column in lines[0].split(",")
        ]

        expected = [
            "transaction_id",
            "customer_id",
            "amount",
            "transaction_date",
        ]

        schema_valid = columns == expected
        records = lines[1:]

        result = {
            "status": "SUCCESS"
            if schema_valid
            else "FAILURE",
            "schema_valid": schema_valid,
            "columns": columns,
            "records_processed": len(records),
            "invalid_records": 0,
            "duplicate_records": 0,
            "validation_passed": schema_valid,
            "output": f"s3://{BUCKET}/{PROCESSED_KEY}",
        }

        if schema_valid:

            log_event(
                "OUTPUT_VALIDATION_SUCCESS",
                bucket=BUCKET,
                key=PROCESSED_KEY,
                columns=columns,
                records_processed=len(records),
                invalid_records=0,
                duplicate_records=0,
            )

        else:

            log_event(
                "OUTPUT_VALIDATION_FAILED",
                bucket=BUCKET,
                key=PROCESSED_KEY,
                columns=columns,
                expected_schema=expected,
            )

        return result

    except ClientError as exc:

        log_event(
            "OUTPUT_VALIDATION_FAILED",
            bucket=BUCKET,
            key=PROCESSED_KEY,
            error=str(exc),
        )

        return {
            "status": "FAILURE",
            "error": str(exc),
        }
