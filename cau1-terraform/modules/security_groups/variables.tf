variable "name" {
  description = "Resource naming prefix"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "my_ip_cidr" {
  description = "List of trusted /32 CIDRs allowed to SSH into the bastion host"
  type        = list(string)
}
