terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  # Remote state (S3 + DynamoDB lock). Configure via backend.hcl.
  # Do NOT create backend resources without cost review + explicit "yes".
  backend "s3" {}
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      project = var.project
      env     = var.env
      managed = "terraform"
    }
  }
}
