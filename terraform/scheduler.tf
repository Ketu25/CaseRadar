resource "aws_scheduler_schedule" "case_check" {
  name       = "${var.project_name}-schedule"
  group_name = "default"

  flexible_time_window {
    mode = "OFF"
  }

  schedule_expression          = var.schedule_expression
  schedule_expression_timezone = var.schedule_timezone

  target {
    arn      = aws_lambda_function.case_tracker.arn
    role_arn = aws_iam_role.scheduler_invoke.arn
  }
}
