resource "aws_vpc" "shop" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  tags = {
    Name = "shop"
  }
}

resource "aws_internet_gateway" "shop" {
  vpc_id = aws_vpc.shop.id
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.shop.id
  cidr_block              = "10.0.1.0/24"
  map_public_ip_on_launch = true
  tags = {
    Name = "shop-public"
  }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.shop.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.shop.id
  }
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# Firewalls. Each server lets in only what it needs, from where it needs it.
resource "aws_security_group" "shop" {
  name        = "shop"
  description = "The shop server"
  vpc_id      = aws_vpc.shop.id
}

resource "aws_security_group" "payments" {
  name        = "payments"
  description = "The payments server"
  vpc_id      = aws_vpc.shop.id
}

data "aws_ec2_managed_prefix_list" "cloudfront" {
  name = "com.amazonaws.global.cloudfront.origin-facing"
}

resource "aws_vpc_security_group_ingress_rule" "shop_web_from_cloudfront" {
  security_group_id = aws_security_group.shop.id
  description       = "The website, only through CloudFront"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
  prefix_list_id    = data.aws_ec2_managed_prefix_list.cloudfront.id
}

resource "aws_vpc_security_group_ingress_rule" "shop_keys_from_payments" {
  security_group_id            = aws_security_group.shop.id
  description                  = "Keycloak public keys, for payments"
  ip_protocol                  = "tcp"
  from_port                    = 8080
  to_port                      = 8080
  referenced_security_group_id = aws_security_group.payments.id
}

resource "aws_vpc_security_group_ingress_rule" "payments_from_shop" {
  security_group_id = aws_security_group.payments.id
  description       = "Payments, only for orders on the shop server"
  ip_protocol       = "tcp"
  from_port         = 8001
  to_port           = 8001
  # Allow the shop group, not an address range: it stays right when servers are replaced and get new addresses.
  referenced_security_group_id = aws_security_group.shop.id
}

resource "aws_vpc_security_group_egress_rule" "shop_out" {
  security_group_id = aws_security_group.shop.id
  description       = "Out to the internet: images, updates, AWS APIs"
  ip_protocol       = "-1"
  cidr_ipv4         = "0.0.0.0/0"
}

resource "aws_vpc_security_group_egress_rule" "payments_out" {
  security_group_id = aws_security_group.payments.id
  description       = "Out to the internet: images, updates, AWS APIs"
  ip_protocol       = "-1"
  cidr_ipv4         = "0.0.0.0/0"
}
