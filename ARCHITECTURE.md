# GenAIOps Architecture: RAG Chatbot CI/CD on AWS

```mermaid
flowchart LR
    Dev["Developer<br/>git push main"] -->|"1. Trigger CI/CD"| GHA["GitHub Actions<br/>deploy-rag-chatbot.yml"]
    GHA -->|"2. Run Unit & API Tests"| Tests["unittest + FastAPI TestClient"]
    Tests -->|"3. OIDC Auth + Docker Build & Push"| ECR["Amazon ECR<br/>rag-chatbot:sha"]
    ECR -->|"4. Rolling Task Update"| ECS["Amazon ECS (Fargate)<br/>rag-chatbot-service"]

    User["Client / Browser"] -->|"HTTP :80"| ALB["Application Load Balancer<br/>/health, /ingest, /chat"]
    ALB -->|"Port 8000"| ECS
    ECS -->|"Titan Embed v2"| BedrockEmbed["Amazon Bedrock<br/>amazon.titan-embed-text-v2:0"]
    ECS -->|"Claude Haiku"| BedrockChat["Amazon Bedrock<br/>anthropic.claude-3-haiku"]
    ECS -.->|"Container Logs"| CW["CloudWatch Logs<br/>/ecs/rag-chatbot"]
```
