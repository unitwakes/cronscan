resource "aws_scheduler_schedule" "s" {
  name                         = "s"
  schedule_expression          = "cron(0 3 * * ? *)"
  schedule_expression_timezone = "Asia/Tokyo"
}
resource "google_cloud_scheduler_job" "g" {
  name      = "g"
  schedule  = "0 3 * * *"
  time_zone = "America/Los_Angeles"
}
resource "aws_cloudwatch_event_rule" "r" {
  schedule_expression = "cron(0 3 31 2 ? *)"
}
