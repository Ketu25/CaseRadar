variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name prefix used for all resources"
  type        = string
  default     = "uscis-case-tracker"
}

variable "notification_email" {
  description = "Email address to receive SNS status-change and failure-alarm notifications"
  type        = string
}

variable "receipt_numbers" {
  description = "USCIS receipt numbers to track (e.g. MSC2190000000)"
  type        = list(string)
}

variable "log_retention_days" {
  description = "CloudWatch Logs retention period, in days"
  type        = number
  default     = 30
}

variable "lambda_timeout" {
  description = "Lambda function timeout, in seconds"
  type        = number
  default     = 60
}

variable "lambda_memory_size" {
  description = "Lambda function memory, in MB"
  type        = number
  default     = 128
}

variable "schedule_expression" {
  description = "EventBridge Scheduler cron expression — defaults to 3x/day at 6am, 12pm, 6pm"
  type        = string
  default     = "cron(0 6,12,18 * * ? *)"
}

variable "schedule_timezone" {
  description = "IANA timezone the schedule is evaluated in (handles DST automatically)"
  type        = string
  default     = "America/New_York"
}
