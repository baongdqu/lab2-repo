terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
}

data "aws_caller_identity" "current" {}

resource "aws_s3_bucket" "tfstate" {
  #checkov:skip=CKV_AWS_144:Cross-region replication omitted for single-region student lab state bucket.
  #checkov:skip=CKV_AWS_145:SSE-S3 AES256 encryption used to avoid extra KMS key monthly fee for student state bucket.
  #checkov:skip=CKV_AWS_18:Access logging omitted for low-cost student lab state bucket.
  #checkov:skip=CKV2_AWS_62:Event notifications not required for Terraform remote state bucket.
  bucket        = coalesce(var.bucket_name, "nt548-lab2-tfstate-${data.aws_caller_identity.current.account_id}")
  force_destroy = var.force_destroy

  tags = {
    Name      = "nt548-lab2-tfstate"
    Project   = "NT548-Lab2"
    ManagedBy = "Terraform"
  }
}

resource "aws_s3_bucket_versioning" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_lifecycle_configuration" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id

  rule {
    id     = "expire-old-state-versions"
    status = "Enabled"

    noncurrent_version_expiration {
      noncurrent_days = 30
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}
