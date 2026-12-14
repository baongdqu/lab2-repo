variable "name" {
  description = "Resource naming prefix"
  type        = string
}

variable "public_subnet_id" {
  description = "Public subnet ID hosting the NAT Gateway"
  type        = string
}
