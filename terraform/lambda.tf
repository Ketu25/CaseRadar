# layers/python/ must be populated (pip install -r layers/requirements.txt
# -t layers/python/) before `terraform apply` — see Phase 5 deployment docs.
data "archive_file" "layer_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../layers"
  output_path = "${path.module}/build/layer.zip"
  excludes    = ["requirements.txt"]
}

resource "aws_lambda_layer_version" "dependencies" {
  layer_name          = "${var.project_name}-deps"
  filename            = data.archive_file.layer_zip.output_path
  source_code_hash    = data.archive_file.layer_zip.output_base64sha256
  compatible_runtimes = ["python3.12"]
}

data "archive_file" "lambda_zip" {
  type        = "zip"
  source_file = "${path.module}/../lambda/lambda_function.py"
  output_path = "${path.module}/build/lambda_function.zip"
}

resource "aws_lambda_function" "case_tracker" {
  function_name = var.project_name
  role          = aws_iam_role.lambda_exec.arn
  handler       = "lambda_function.lambda_handler"
  runtime       = "python3.12"
  timeout       = var.lambda_timeout
  memory_size   = var.lambda_memory_size

  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256

  layers = [aws_lambda_layer_version.dependencies.arn]

  environment {
    variables = {
      DYNAMODB_TABLE_NAME   = aws_dynamodb_table.case_status.name
      SNS_TOPIC_ARN         = aws_sns_topic.status_updates.arn
      RECEIPT_NUMBERS_PARAM = aws_ssm_parameter.receipt_numbers.name
      LOG_LEVEL             = "INFO"
    }
  }

  # Ensures our 30-day-retention log group exists before the function can
  # write to it, instead of Lambda auto-creating one with no expiration.
  depends_on = [aws_cloudwatch_log_group.lambda]
}
