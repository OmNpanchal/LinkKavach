module "network" {
  source             = "../../modules/network"
  project            = var.project
  env                = var.env
  vpc_cidr           = var.vpc_cidr
  az_count           = var.az_count
  enable_nat_gateway = var.enable_nat_gateway
  single_nat_gateway = var.single_nat_gateway
}

module "data" {
  source  = "../../modules/data"
  project = var.project
  env     = var.env
}

module "iam" {
  source      = "../../modules/iam"
  project     = var.project
  env         = var.env
  sqs_arn     = module.data.sqs_queue_arn
  ddb_arn     = module.data.dynamodb_table_arn
  s3_bucket_arn = module.data.s3_bucket_arn
}

module "eks" {
  source                      = "../../modules/eks"
  project                     = var.project
  env                         = var.env
  cluster_version             = var.cluster_version
  vpc_id                      = module.network.vpc_id
  private_subnet_ids          = module.network.private_subnet_ids
  public_subnet_ids           = module.network.public_subnet_ids
  app_node_instance_types     = var.app_node_instance_types
  scanner_node_instance_types = var.scanner_node_instance_types
  scanner_use_spot            = var.scanner_use_spot
}

module "edge" {
  source      = "../../modules/edge"
  project     = var.project
  env         = var.env
  domain_name = var.domain_name
}
