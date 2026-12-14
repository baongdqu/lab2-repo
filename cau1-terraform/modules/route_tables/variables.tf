variable "name" {
  description = "Resource naming prefix"
  type        = string
}

variable "vpc_id" {
  description = "VPC ID"
  type        = string
}

variable "igw_id" {
  description = "Internet Gateway ID for public default route"
  type        = string
}

variable "nat_gateway_id" {
  description = "NAT Gateway ID for private default route"
  type        = string
}

variable "public_subnet_id" {
  description = "Public subnet ID"
  type        = string
}

variable "private_subnet_id" {
  description = "Private subnet ID"
  type        = string
}
