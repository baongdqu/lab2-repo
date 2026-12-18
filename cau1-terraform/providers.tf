terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Partial S3 backend configuration; supply bucket/region/lock settings via
  # -backend-config=backend.hcl or GitHub Actions workflow variables.
  backend "s3" {}
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = "NT548-Lab2"
      ManagedBy = "Terraform"
      Part      = "Cau1"
    }
  }
}
