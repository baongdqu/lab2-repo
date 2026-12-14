variable "region" {
  description = "AWS region for Baseline Infrastructure deployment"
  type        = string
  default     = "ap-southeast-2"
}

variable "name" {
  description = "Resource naming prefix for all Baseline Infrastructure resources"
  type        = string
  default     = "lab2-tf"
}

variable "vpc_cidr" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.0.0.0/16"

  validation {
    condition     = can(cidrhost(var.vpc_cidr, 0))
    error_message = "vpc_cidr must be a valid IPv4 CIDR block."
  }
}

variable "public_subnet_cidr" {
  description = "CIDR block for the public subnet"
  type        = string
  default     = "10.0.1.0/24"

  validation {
    condition     = can(cidrhost(var.public_subnet_cidr, 0))
    error_message = "public_subnet_cidr must be a valid IPv4 CIDR block."
  }
}

variable "private_subnet_cidr" {
  description = "CIDR block for the private subnet"
  type        = string
  default     = "10.0.2.0/24"

  validation {
    condition     = can(cidrhost(var.private_subnet_cidr, 0))
    error_message = "private_subnet_cidr must be a valid IPv4 CIDR block."
  }
}

variable "availability_zone" {
  description = "Pinned Availability Zone in ap-southeast-2 for deterministic subnet placement"
  type        = string
  default     = "ap-southeast-2a"
}

variable "my_ip_cidr" {
  description = "List of trusted /32 IPv4 CIDRs allowed to SSH into the bastion host"
  type        = list(string)
  default     = ["203.0.113.10/32"]

  validation {
    condition = length(var.my_ip_cidr) > 0 && alltrue([
      for cidr in var.my_ip_cidr :
      can(cidrhost(cidr, 0)) && endswith(cidr, "/32") && cidr != "0.0.0.0/0"
    ])
    error_message = "my_ip_cidr must contain at least one explicit /32 CIDR (never 0.0.0.0/0)."
  }
}

variable "key_name" {
  description = "Existing EC2 Key Pair name in ap-southeast-2"
  type        = string

  validation {
    condition     = length(trimspace(var.key_name)) > 0
    error_message = "key_name must not be empty."
  }
}

variable "instance_type" {
  description = "EC2 instance type for public bastion and private instance"
  type        = string
  default     = "t3.micro"
}
