variable "project" { type = string }
variable "env" { type = string }

locals { name = "${var.project}-${var.env}" }

resource "aws_sqs_queue" "dlq" {
  name                      = "${local.name}-scan-dlq"
  message_retention_seconds = 1209600
}

resource "aws_sqs_queue" "scan" {
  name                       = "${local.name}-scan-queue"
  visibility_timeout_seconds = 120
  message_retention_seconds  = 345600
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dlq.arn
    maxReceiveCount     = 3
  })
}

resource "aws_dynamodb_table" "scans" {
  name         = "${local.name}-scans"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "scanId"

  attribute {
    name = "scanId"
    type = "S"
  }

  point_in_time_recovery { enabled = true }
  server_side_encryption { enabled = true }

  tags = { Name = "${local.name}-scans" }
}

resource "aws_s3_bucket" "screenshots" {
  bucket = "${local.name}-screenshots-${data.aws_caller_identity.current.account_id}"
}

data "aws_caller_identity" "current" {}

resource "aws_s3_bucket_public_access_block" "screenshots" {
  bucket                  = aws_s3_bucket.screenshots.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "screenshots" {
  bucket = aws_s3_bucket.screenshots.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "screenshots" {
  bucket = aws_s3_bucket.screenshots.id
  rule {
    id     = "expire-screenshots-7-days"
    status = "Enabled"
    filter { prefix = "screenshots/" }
    expiration { days = 7 }
  }
}

resource "aws_ecr_repository" "api" {
  name                 = "${local.name}-api"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
}
resource "aws_ecr_repository" "web" {
  name                 = "${local.name}-web"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
}
resource "aws_ecr_repository" "worker" {
  name                 = "${local.name}-worker"
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration { scan_on_push = true }
}

output "sqs_queue_url" { value = aws_sqs_queue.scan.url }
output "sqs_queue_arn" { value = aws_sqs_queue.scan.arn }
output "dynamodb_table_name" { value = aws_dynamodb_table.scans.name }
output "dynamodb_table_arn" { value = aws_dynamodb_table.scans.arn }
output "s3_bucket_name" { value = aws_s3_bucket.screenshots.bucket }
output "s3_bucket_arn" { value = aws_s3_bucket.screenshots.arn }
output "ecr_api_repo" { value = aws_ecr_repository.api.repository_url }
output "ecr_web_repo" { value = aws_ecr_repository.web.repository_url }
output "ecr_worker_repo" { value = aws_ecr_repository.worker.repository_url }
