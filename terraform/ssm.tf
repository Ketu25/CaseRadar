resource "aws_ssm_parameter" "receipt_numbers" {
  name  = "/${var.project_name}/receipt-numbers"
  type  = "StringList"
  value = join(",", var.receipt_numbers)
}
