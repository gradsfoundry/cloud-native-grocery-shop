output "shop_url" {
  description = "Your shop, live"
  value       = "https://${aws_cloudfront_distribution.shop.domain_name}"
}

output "deploy_role" {
  description = "The role your pipeline takes on, to deploy"
  value       = aws_iam_role.deploy.arn
}
