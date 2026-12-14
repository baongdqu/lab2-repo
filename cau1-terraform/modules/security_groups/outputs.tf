output "public_sg_id" {
  description = "Bastion security group ID"
  value       = aws_security_group.public.id
}

output "private_sg_id" {
  description = "Private instance security group ID"
  value       = aws_security_group.private.id
}
