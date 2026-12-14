output "vpc_id" {
  description = "ID of the created VPC"
  value       = module.vpc.vpc_id
}

output "public_subnet_id" {
  description = "ID of the public subnet"
  value       = module.vpc.public_subnet_id
}

output "private_subnet_id" {
  description = "ID of the private subnet"
  value       = module.vpc.private_subnet_id
}

output "igw_id" {
  description = "ID of the Internet Gateway"
  value       = module.vpc.igw_id
}

output "default_sg_id" {
  description = "ID of the locked-down VPC default security group"
  value       = module.vpc.default_sg_id
}

output "nat_gateway_id" {
  description = "ID of the NAT Gateway"
  value       = module.nat.nat_gateway_id
}

output "nat_public_ip" {
  description = "Elastic IP address attached to the NAT Gateway"
  value       = module.nat.nat_public_ip
}

output "public_route_table_id" {
  description = "ID of the public route table"
  value       = module.route_tables.public_route_table_id
}

output "private_route_table_id" {
  description = "ID of the private route table"
  value       = module.route_tables.private_route_table_id
}

output "public_sg_id" {
  description = "ID of the bastion security group"
  value       = module.security_groups.public_sg_id
}

output "private_sg_id" {
  description = "ID of the private instance security group"
  value       = module.security_groups.private_sg_id
}

output "public_instance_public_ip" {
  description = "Public IP address of the bastion EC2 instance"
  value       = module.ec2.public_instance_public_ip
}

output "private_instance_private_ip" {
  description = "Private IP address of the private EC2 instance"
  value       = module.ec2.private_instance_private_ip
}

output "ssh_public" {
  description = "SSH command to connect to the bastion instance"
  value       = "ssh -A -i ~/.ssh/${var.key_name}.pem ec2-user@${module.ec2.public_instance_public_ip}"
}

output "ssh_private_via_bastion" {
  description = "ProxyJump SSH command to reach the private EC2 instance via bastion"
  value       = "ssh -J ec2-user@${module.ec2.public_instance_public_ip} ec2-user@${module.ec2.private_instance_private_ip}"
}
