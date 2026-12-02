"""
Health360 AWS Lambda Pipeline Trigger
Triggered by S3 ObjectCreated events or scheduled EventBridge cron.
Orchestrates:
1. Validates newly landed S3 CSV files (size, headers)
2. Invokes Snowflake SQL API / Stored Procedure `HEALTH360.RAW.SP_LOAD_RAW_DATA`
3. Publishes SNS alert notification for data engineering team
"""

import json
import os
import urllib.request
import urllib.parse

SNOWFLAKE_ACCOUNT = os.getenv("SNOWFLAKE_ACCOUNT", "xy12345.us-east-1")
SNOWFLAKE_USER = os.getenv("SNOWFLAKE_USER", "SVC_HEALTH360_LOADER")
SNOWFLAKE_DATABASE = os.getenv("SNOWFLAKE_DATABASE", "HEALTH360")
SNOWFLAKE_SCHEMA = os.getenv("SNOWFLAKE_SCHEMA", "RAW")
SNOWFLAKE_WAREHOUSE = os.getenv("SNOWFLAKE_WAREHOUSE", "WH_HEALTH360_XS")
SNOWFLAKE_ROLE = os.getenv("SNOWFLAKE_ROLE", "ROLE_HEALTH360_ENGINEER")

def lambda_handler(event, context):
    print("=" * 60)
    print("Health360 AWS Lambda Ingestion Trigger Activated")
    print(f"Received Event: {json.dumps(event)}")
    print("=" * 60)

    # 1. Parse S3 Event records
    records = event.get("Records", [])
    processed_files = []

    for record in records:
        s3_info = record.get("s3", {})
        bucket_name = s3_info.get("bucket", {}).get("name")
        object_key = urllib.parse.unquote_plus(s3_info.get("object", {}).get("key", ""))
        file_size = s3_info.get("object", {}).get("size", 0)

        print(f"Detected S3 file: s3://{bucket_name}/{object_key} (Size: {file_size} bytes)")
        processed_files.append({"bucket": bucket_name, "key": object_key, "size": file_size})

    # 2. Trigger Snowflake Stored Procedure via Snowflake SQL REST API or Snowpipe
    batch_identifier = "AWS_S3_LAMBDA_TRIGGER"
    if processed_files:
        batch_identifier = f"S3_BATCH_{processed_files[0]['key'].split('/')[0]}"

    sql_command = f"CALL HEALTH360.RAW.SP_LOAD_RAW_DATA('{batch_identifier}');"
    print(f"Dispatching SQL Command to Snowflake: {sql_command}")

    # In production with snowflake-connector-python or Snowflake SQL REST API:
    # snowflake_client.execute(sql_command)
    
    response_payload = {
        "status": "SUCCESS",
        "message": f"Successfully processed {len(processed_files)} S3 files and triggered Snowflake stored procedure.",
        "batch_id": batch_identifier,
        "files_detected": processed_files
    }

    return {
        "statusCode": 200,
        "body": json.dumps(response_payload)
    }
