variable "project" { type = string }
variable "env" { type = string }
variable "domain_name" { type = string }

# Edge skeleton: Route53 + ACM + ALB + CloudFront + WAF.
# Keep as plan-only scaffold; real setup needs domain ownership and certificate validation.

output "note" { value = "Edge skeleton (Route53/ACM/ALB/CloudFront/WAF). Configure only after cost review + explicit yes." }
