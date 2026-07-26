resource "aws_dynamodb_table" "case_status" {
  name         = "${var.project_name}-status"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "receipt_number"

  attribute {
    name = "receipt_number"
    type = "S"
  }
}
