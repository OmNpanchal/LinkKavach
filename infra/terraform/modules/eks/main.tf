variable "project" { type = string }
variable "env" { type = string }
variable "cluster_version" { type = string }
variable "vpc_id" { type = string }
variable "private_subnet_ids" { type = list(string) }
variable "public_subnet_ids" { type = list(string) }
variable "app_node_instance_types" { type = list(string) }
variable "scanner_node_instance_types" { type = list(string) }
variable "scanner_use_spot" { type = bool }

# Minimal EKS skeleton (plan-only). For production, prefer terraform-aws-modules/eks/aws.
# This shows required separation: app node group + scanner node group.

output "cluster_name" { value = "${var.project}-${var.env}" }
output "cluster_note" { value = "EKS skeleton module - expand with aws_eks_cluster, node groups, addons, IRSA OIDC, Karpenter. Do not apply without cost+yes." }
