output "nat_gateway_id" {
  description = "NAT Gateway ID"
  value       = aws_nat_gateway.this.id
}

output "nat_public_ip" {
  description = "Public Elastic IP of the NAT Gateway"
  value       = aws_eip.nat.public_ip
}
