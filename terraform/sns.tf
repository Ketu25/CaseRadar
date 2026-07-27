# A single topic covers both status-change notifications and the Lambda
# failure alarm (cloudwatch.tf) — one email subscription is enough for a
# project this size.
resource "aws_sns_topic" "status_updates" {
  name = "${var.project_name}-status-updates"
}

resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.status_updates.arn
  protocol  = "email"
  endpoint  = var.notification_email
}
