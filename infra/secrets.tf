# Passwords, made by Terraform, kept encrypted in AWS Systems Manager Parameter Store.
# The servers read them when they deploy. They are never in Git, or on your laptop.
resource "random_password" "secret" {
  for_each = toset(["postgres-password", "orders-client-secret", "keycloak-admin-password", "grafana-admin-password"])
  length   = 32
  special  = false
}

resource "aws_ssm_parameter" "secret" {
  for_each = random_password.secret
  name     = "/shop/${each.key}"
  type     = "SecureString"
  value    = each.value.result
}

# Settings that are not secret: where things are.
resource "aws_ssm_parameter" "setting" {
  for_each = {
    "repository"  = lower(var.repository)
    "shop-ip"     = aws_instance.shop.private_ip
    "payments-ip" = aws_instance.payments.private_ip
  }
  name  = "/shop/${each.key}"
  type  = "String"
  value = each.value
}
