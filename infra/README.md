# Infra (Terraform)

Infrastructure as Code lives here.

- `terraform/modules/` - reusable modules (VPC, EKS, ECR, SQS, DynamoDB, S3, etc.)
- `terraform/envs/dev` - dev environment composition
- `terraform/envs/prod` - prod environment composition

Safety rule:
- Never run `terraform apply` or `terraform destroy` without showing estimated cost and getting clear "yes".
