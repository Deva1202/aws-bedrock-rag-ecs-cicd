output "ecr_repository_url" {
  description = "Amazon ECR Repository URL"
  value       = aws_ecr_repository.rag_app.repository_url
}

output "alb_dns_name" {
  description = "Application Load Balancer DNS URL for the RAG Chatbot"
  value       = "http://${aws_lb.alb.dns_name}"
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "ecs_service_name" {
  value = aws_ecs_service.rag_service.name
}

output "github_actions_role_arn" {
  description = "Add this ARN as AWS_GITHUB_ACTIONS_ROLE_ARN secret in GitHub"
  value       = aws_iam_role.github_actions.arn
}
