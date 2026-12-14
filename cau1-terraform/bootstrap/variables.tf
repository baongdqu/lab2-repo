variable "region" {
  description = "AWS region for the Terraform remote state bucket"
  type        = string
  default     = "ap-southeast-2"
}

variable "bucket_name" {
  description = "Optional custom S3 bucket name for Terraform state (defaults to nt548-lab2-tfstate-<account-id>)"
  type        = string
  default     = null
}

variable "force_destroy" {
  description = "Allow Terraform destroy to delete the state bucket even if state versions remain"
  type        = bool
  default     = false
}
