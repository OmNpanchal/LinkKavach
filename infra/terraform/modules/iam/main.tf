variable "project" { type = string }
variable "env" { type = string }
variable "sqs_arn" { type = string }
variable "ddb_arn" { type = string }
variable "s3_bucket_arn" { type = string }

# IAM/IRSA skeleton. Real implementation should create OIDC provider-linked roles with least privilege.
# API role: sqs:SendMessage, dynamodb:GetItem/PutItem/UpdateItem, s3:GetObject (if proxy)
# Worker role: sqs:ReceiveMessage/DeleteMessage, dynamodb:UpdateItem/GetItem, s3:PutObject

output "note" { value = "IRSA role skeleton - add aws_iam_role + policies with least privilege. No apply without cost+yes." }
