resource "aws_security_group" "public" {
  #checkov:skip=CKV_AWS_382:Outbound internet access on bastion is required for OS package updates and connectivity checks.
  #checkov:skip=CKV2_AWS_5:Attached in sibling module.ec2 via public_sg_id output.
  name        = "${var.name}-public-sg"
  description = "Allow SSH inbound only from trusted student /32 CIDRs"
  vpc_id      = var.vpc_id

  ingress {
    description = "SSH from trusted operator /32 CIDRs"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = var.my_ip_cidr
  }

  egress {
    description = "Allow all outbound traffic from bastion"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.name}-public-sg"
  }
}

resource "aws_security_group" "private" {
  #checkov:skip=CKV_AWS_382:Outbound internet access via NAT Gateway is required by Lab 1/Lab 2 private instance connectivity verification.
  #checkov:skip=CKV2_AWS_5:Attached in sibling module.ec2 via private_sg_id output.
  name        = "${var.name}-private-sg"
  description = "Allow SSH inbound only from the bastion security group"
  vpc_id      = var.vpc_id

  ingress {
    description     = "SSH from bastion security group only"
    from_port       = 22
    to_port         = 22
    protocol        = "tcp"
    security_groups = [aws_security_group.public.id]
  }

  egress {
    description = "Allow all outbound traffic via NAT Gateway"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.name}-private-sg"
  }
}
