output "vpc_id" { value = module.network.vpc_id }
output "eks_cluster_name" { value = module.eks.cluster_name }
output "sqs_queue_url" { value = module.data.sqs_queue_url }
output "dynamodb_table_name" { value = module.data.dynamodb_table_name }
output "screenshots_bucket" { value = module.data.s3_bucket_name }
