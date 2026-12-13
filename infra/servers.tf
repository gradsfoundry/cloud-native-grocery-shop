# Ubuntu 24.04, the latest image, as published by Canonical
data "aws_ssm_parameter" "ubuntu" {
  name = "/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id"
}

# What the servers themselves may do: be managed through Systems Manager, and read /shop/ parameters
resource "aws_iam_role" "server" {
  name = "shop-server"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "server_ssm" {
  role       = aws_iam_role.server.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "server_parameters" {
  name = "read-shop-parameters"
  role = aws_iam_role.server.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["ssm:GetParameter"]
      Resource = "arn:aws:ssm:${var.region}:*:parameter/shop/*"
    }]
  })
}

resource "aws_iam_instance_profile" "server" {
  name = "shop-server"
  role = aws_iam_role.server.name
}

resource "aws_instance" "shop" {
  ami                    = data.aws_ssm_parameter.ubuntu.value
  instance_type          = "m7i-flex.large"
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.shop.id]
  iam_instance_profile   = aws_iam_instance_profile.server.name
  user_data = replace(templatefile("${path.module}/server-setup.sh", {
    role = "shop", region = var.region, repository = lower(var.repository)
  }), "\r\n", "\n")
  root_block_device {
    volume_size = 30
  }
  tags = {
    Name = "shop"
    Role = "shop"
  }
}

resource "aws_instance" "payments" {
  ami                    = data.aws_ssm_parameter.ubuntu.value
  instance_type          = "t3.micro"
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.payments.id]
  iam_instance_profile   = aws_iam_instance_profile.server.name
  user_data = replace(templatefile("${path.module}/server-setup.sh", {
    role = "payments", region = var.region, repository = lower(var.repository)
  }), "\r\n", "\n")
  tags = {
    Name = "payments"
    Role = "payments"
  }
}
