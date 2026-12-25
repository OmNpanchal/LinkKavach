variable "project" { type = string  default = "linkkavach" }
variable "env" { type = string default = "dev" }
variable "aws_region" { type = string default = "us-east-1" }
variable "vpc_cidr" { type = string default = "10.20.0.0/16" }
variable "az_count" { type = number default = 2 }
variable "enable_nat_gateway" { type = bool default = true }
variable "single_nat_gateway" { type = bool default = true } # cost saver for dev

variable "cluster_version" { type = string default = "1.30" }
variable "app_node_instance_types" { type = list(string) default = ["t3.medium"] }
variable "scanner_node_instance_types" { type = list(string) default = ["t3.large"] }
variable "scanner_use_spot" { type = bool default = true }

variable "domain_name" { type = string default = "" } # optional
