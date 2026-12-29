# Automated CI/CD Pipeline for a RAG Chatbot (Amazon Bedrock + ECS Fargate + GitHub Actions)

An end-to-end **GenAIOps / MLOps** project on AWS featuring **Amazon Bedrock** (`amazon.titan-embed-text-v2:0` + `us.anthropic.claude-haiku-4-5-20251001-v1:0`), **FastAPI**, **Docker**, **Terraform**, **Amazon ECR**, **Amazon ECS (Fargate)**, **ALB**, and **GitHub Actions (OIDC)**.

![Architecture Diagram](images/architecture.jpg)

---

## Project Structure

- [app/main.py](app/main.py) — FastAPI endpoints (`GET /health`, `POST /ingest`, `POST /chat`)
- [app/rag_engine.py](app/rag_engine.py) — Text chunking, cosine similarity retrieval, and Amazon Bedrock Titan/Claude integration
- [Dockerfile](Dockerfile) — Non-root Python 3.12-slim container image
- [terraform/main.tf](terraform/main.tf) — ECR, VPC, ALB, ECS Fargate Cluster/Service, IAM Task Role (`bedrock:InvokeModel`), CloudWatch Logs (`/ecs/rag-chatbot`)
- [.github/workflows/deploy-rag-chatbot.yml](.github/workflows/deploy-rag-chatbot.yml) — Automated CI/CD workflow (Test → OIDC Auth → ECR Push → ECS Fargate Deploy)
- [tests/test_rag_chatbot.py](tests/test_rag_chatbot.py) — Unit & FastAPI `TestClient` tests (mocked Bedrock for CI)
- [ARCHITECTURE.md](ARCHITECTURE.md) — Mermaid architecture diagram

---

## Complete Step-by-Step Process

### Step 1: Run Unit & Live Bedrock Tests Locally
```powershell
cd aws-bedrock-rag-ecs-cicd
python -m venv .venv
.\.venv\Scripts\pip install -r app\requirements.txt httpx
.\.venv\Scripts\python -m unittest discover -s tests -v
```

### Step 2: Push Code to Your GitHub Repository (`https://github.com/Deva1202`)
1. Create an empty repository named **`aws-bedrock-rag-ecs-cicd`** on GitHub (`https://github.com/Deva1202`).
2. Push from PowerShell:
   ```powershell
   git remote add origin https://github.com/Deva1202/aws-bedrock-rag-ecs-cicd.git
   git push -u origin main
   ```

### Step 3: Provision AWS Infrastructure with Terraform (`us-east-1`)
```powershell
cd terraform
terraform init
terraform plan
terraform apply -auto-approve
```
Save the outputs: `ecr_repository_url`, `alb_dns_name`, `ecs_cluster_name`, `ecs_service_name`.

### Step 4: Configure GitHub Actions OIDC Secret
1. Create an AWS IAM OIDC Identity Provider for `token.actions.githubusercontent.com` and an IAM Role (`GitHubActionsECSRole`) trusting `repo:Deva1202/aws-bedrock-rag-ecs-cicd:*` with ECR push + ECS deploy permissions.
2. In GitHub → **Settings → Secrets and variables → Actions**, add:
   - `AWS_GITHUB_ACTIONS_ROLE_ARN` = `arn:aws:iam::<ACCOUNT_ID>:role/GitHubActionsECSRole`

### Step 5: Trigger Automated CI/CD Deployment
Push any commit to `main`. GitHub Actions will automatically:
1. Run `unittest` checks (`test` job)
2. Authenticate to AWS via OIDC
3. Build & push the Docker image to Amazon ECR (`rag-chatbot:<sha>`)
4. Update the ECS Fargate task definition and perform a rolling deployment behind the ALB

### Step 6: Test the Live Deployed RAG Chatbot
```powershell
# 1. Health check
curl http://<alb_dns_name>/health

# 2. Ingest a runbook document
curl -X POST http://<alb_dns_name>/ingest -H "Content-Type: application/json" `
  -d '{"source":"ecs-runbook.md","content":"To rollback a failed ECS deployment, run aws ecs update-service --cluster prod --service payment-service --task-definition payment:PREVIOUS_REV"}'

# 3. Ask a question (Titan Embeddings + Claude Haiku 4.5)
curl -X POST http://<alb_dns_name>/chat -H "Content-Type: application/json" `
  -d '{"question":"How do I rollback a failed ECS deployment?","top_k":2}'
```

### Step 7: Cleanup AWS Resources
```powershell
cd terraform
terraform destroy -auto-approve
```
