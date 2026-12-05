"""Create the private local state bucket and enable object versioning."""

import os
import time

import boto3
from botocore.exceptions import ClientError, EndpointConnectionError


def client():
    return boto3.client(
        "s3",
        endpoint_url=os.getenv("STATE_ENDPOINT", "http://127.0.0.1:9000"),
        region_name="us-east-1",
    )


def main():
    s3 = client()
    bucket = "praktikum-state"
    for attempt in range(30):
        try:
            s3.list_buckets()
            break
        except EndpointConnectionError:
            if attempt == 29:
                raise
            time.sleep(2)
    try:
        s3.head_bucket(Bucket=bucket)
    except ClientError as error:
        if error.response["ResponseMetadata"]["HTTPStatusCode"] != 404:
            raise
        s3.create_bucket(Bucket=bucket)
    s3.put_bucket_versioning(Bucket=bucket, VersioningConfiguration={"Status": "Enabled"})
    assert s3.get_bucket_versioning(Bucket=bucket)["Status"] == "Enabled"
    print("Private state bucket ready; versioning Enabled")


if __name__ == "__main__":
    main()
