import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# `lambda` is a Python keyword, so lambda/ can't be imported as a package.
# Put it on sys.path so tests import lambda_function the same way the Lambda
# runtime does.
sys.path.insert(0, str(REPO_ROOT / "lambda"))

# lambda_function creates its boto3 clients at import time (the AWS-recommended
# pattern for reusing connections across warm invocations), and boto3 raises
# NoRegionError if no region is configured. These must therefore be set before
# lambda_function is imported anywhere. The credentials are dummies — every test
# stubs the AWS calls, so nothing here ever reaches real AWS.
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_SECURITY_TOKEN", "testing")
os.environ.setdefault("AWS_SESSION_TOKEN", "testing")

os.environ.setdefault("DYNAMODB_TABLE_NAME", "test-case-status")
os.environ.setdefault("SNS_TOPIC_ARN", "arn:aws:sns:us-east-1:123456789012:test-topic")
os.environ.setdefault("RECEIPT_NUMBERS_PARAM", "/test/receipt-numbers")


def load_fixture(name):
    """Read a saved USCIS HTML response from tests/fixtures/."""
    return (Path(__file__).parent / "fixtures" / name).read_text()
