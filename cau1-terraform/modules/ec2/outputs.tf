output "public_instance_id" {
  description = "Bastion EC2 instance ID"
  value       = aws_instance.public.id
}

output "public_instance_public_ip" {
  description = "Bastion EC2 public IP"
  value       = aws_instance.public.public_ip
}

output "private_instance_id" {
  description = "Private EC2 instance ID"
  value       = aws_instance.private.id
}

output "private_instance_private_ip" {
  description = "Private EC2 private IP"
  value       = aws_instance.private.private_ip
}
