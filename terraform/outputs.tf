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
