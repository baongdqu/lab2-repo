output "state_bucket_name" {
  description = "S3 bucket name to pass as TF_STATE_BUCKET in GitHub Actions or backend.hcl"
  value       = aws_s3_bucket.tfstate.bucket
}

output "state_bucket_arn" {
  description = "ARN of the Terraform remote state S3 bucket"
  value       = aws_s3_bucket.tfstate.arn
}
