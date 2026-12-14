# NT548 Practice Lab 02 — AWS IaC Automation & Microservices CI/CD

Automated infrastructure-as-code (IaC) and microservices CI/CD pipelines built on top of the Lab 1 AWS **Baseline Infrastructure** (`ap-southeast-2`).

---

## Repository Structure

```text
devops-lab2/
├── .github/workflows/
│   └── terraform.yml              # Câu 1: fmt, validate, Checkov, plan, apply, destroy
├── cau1-terraform/
│   ├── bootstrap/                 # S3 remote state bucket bootstrap module
│   ├── modules/                   # Hardened VPC, NAT, Route Tables, Security Groups, EC2
│   ├── main.tf
│   ├── providers.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── backend.hcl.example
│   └── terraform.tfvars.example
├── cau2-cloudformation/
│   ├── pipeline-bootstrap.yaml    # Separate CodeCommit, S3, IAM, CodeBuild, CodePipeline stack
│   ├── buildspec.yml              # 3-phase CodeBuild: cfn-lint + Taskcat -> package -> artifacts
│   ├── .cfnlintrc
│   ├── .taskcat.yml
│   ├── params/prod-params.json
│   └── templates/
│       ├── main.yaml              # Parent stack orchestrating 5 nested stacks
│       └── nested/                # vpc, nat, route-tables, security-groups, ec2
└── cau3-microservices-cicd/
    ├── Jenkinsfile                # Declarative 7-stage CI/CD pipeline
    ├── sonar-project.properties
    ├── runtime/
    │   ├── docker-compose.yml     # Local Microservices Runtime (Jenkins + SonarQube)
    │   └── jenkins/               # Custom Jenkins LTS image (Docker CLI, kubectl, Trivy, SonarScanner)
    ├── services/
    │   ├── task-service/          # Backend FastAPI + SQLite microservice + pytest suite
    │   └── api-gateway/           # Gateway + HTML dashboard + pytest contract suite
    └── k8s/                       # Namespace, ConfigMap, Deployments, Services (NodePort 30080)
```

---

## Prerequisites & Recommended Tool Versions

| Component | Recommended Version | Used In |
| --- | --- | --- |
| Terraform | `>= 1.10.0` (workflow uses `1.10.5`) | Câu 1 |
| Checkov | `>= 3.2` | Câu 1 |
| AWS CLI | `v2` (`ap-southeast-2`) | Câu 1, Câu 2 |
| cfn-lint | `>= 1.20` | Câu 2 |
| Taskcat | `>= 0.9.40` | Câu 2 |
| Docker Desktop | Engine + Kubernetes enabled | Câu 3 |
| kubectl | `>= 1.31` | Câu 3 |
| Python | `3.12+` | Câu 3 tests / linters |

---

## Câu 1: AWS Infrastructure with Terraform, Checkov & GitHub Actions

### 1.1 Architecture & Hardening Highlights
- **Baseline Infrastructure** preserved in `ap-southeast-2`: VPC (`10.0.0.0/16`), public/private subnets (`10.0.1.0/24`, `10.0.2.0/24`), Internet Gateway, NAT Gateway + EIP, route tables, bastion/private Security Groups, and bastion/private EC2 instances.
- **Checkov Hardening**:
  - `map_public_ip_on_launch = false` on subnets (`CKV_AWS_130`); public IP attached explicitly only on bastion EC2.
  - IMDSv2 enforced (`http_tokens = "required"` — `CKV_AWS_79`), encrypted gp3 root EBS (`CKV_AWS_8`), `ebs_optimized = true` (`CKV_AWS_135`), detailed monitoring (`CKV_AWS_126`).
  - VPC default security group locked down (`CKV2_AWS_12`).
  - Input validation requires explicit `/32` CIDRs for bastion SSH (`never 0.0.0.0/0`).
  - Justified lab exceptions (e.g., `CKV2_AWS_11` VPC Flow Logs cost, `CKV_AWS_88` bastion public IP) are documented inline with `#checkov:skip=...`.

### 1.2 Bootstrap Remote S3 State
Run once from `cau1-terraform/bootstrap/` using local AWS credentials:

```bash
cd cau1-terraform/bootstrap
terraform init
terraform apply -var="region=ap-southeast-2"
terraform output -raw state_bucket_name
```

Also ensure an EC2 Key Pair exists in `ap-southeast-2` (for example `lab2-key`).

### 1.3 Configure GitHub Repository Secrets & Variables
In GitHub **Settings -> Secrets and variables -> Actions**:

| Type | Name | Example / Description |
| --- | --- | --- |
| Variable | `TF_STATE_BUCKET` | Output from `bootstrap` (e.g. `nt548-lab2-tfstate-123456789012`) |
| Variable (preferred) | `AWS_ROLE_ARN` | OIDC IAM Role ARN trusted by GitHub Actions |
| Secret (fallback) | `AWS_ACCESS_KEY_ID` | IAM access key (used only if `AWS_ROLE_ARN` is unset) |
| Secret (fallback) | `AWS_SECRET_ACCESS_KEY` | IAM secret key (used only if `AWS_ROLE_ARN` is unset) |
| Secret | `EC2_KEY_NAME` | Existing EC2 Key Pair name in `ap-southeast-2` (e.g. `lab2-key`) |
| Secret | `MY_IP_CIDR` | JSON list of trusted `/32` CIDRs, e.g. `["203.0.113.10/32"]` |

Optional: configure a GitHub **Environment** named `production` with required reviewers to gate `apply` and `destroy`.

### 1.4 Run & Verify Câu 1
- **Local static validation**:
  ```bash
  terraform -chdir=cau1-terraform fmt -check -recursive
  terraform -chdir=cau1-terraform init -backend=false
  terraform -chdir=cau1-terraform validate
  checkov -d cau1-terraform --framework terraform --compact
  ```
- **CI/CD execution**:
  - Open a Pull Request or push to `main` touching `cau1-terraform/**` to trigger `validate-and-scan` -> `plan` (and `apply` on `main`).
  - Or run **Actions -> Cau 1 - Terraform CI/CD & Checkov Gate -> Run workflow** with `action=plan`, `action=apply`, or `action=destroy`.
- **Verification**: Check the GitHub Actions job summary for Checkov results and `Baseline Infrastructure Outputs`, then verify SSH jump:
  ```bash
  ssh -A -i ~/.ssh/lab2-key.pem ec2-user@<public_instance_public_ip>
  ssh ec2-user@<private_instance_private_ip>
  curl -I https://aws.amazon.com   # Verifies NAT Gateway outbound routing from private EC2
  ```

---

## Câu 2: AWS CloudFormation with cfn-lint, Taskcat & AWS CodePipeline

### 2.1 Prerequisites
- **AWS CodeCommit availability note**: Ensure AWS CodeCommit is enabled in `ap-southeast-2` on your AWS account (some newer AWS accounts require enabling CodeCommit or using an account that already has CodeCommit access) and configure Git credentials (`git-remote-codecommit` or IAM HTTPS Git credentials).

### 2.2 Local Static Validation
```bash
cfn-lint cau2-cloudformation/pipeline-bootstrap.yaml
cfn-lint cau2-cloudformation/templates/main.yaml cau2-cloudformation/templates/nested/*.yaml
```

### 2.3 Deploy Pipeline Bootstrap Stack (Separate from Baseline)
```bash
aws cloudformation deploy \
  --region ap-southeast-2 \
  --stack-name nt548-lab2-bootstrap \
  --template-file cau2-cloudformation/pipeline-bootstrap.yaml \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides \
    ProjectName=nt548-lab2 \
    RepositoryName=nt548-lab2-cfn \
    BaselineStackName=nt548-lab2-baseline \
    AllowedSshCidr=<YOUR_PUBLIC_IP>/32 \
    BaselineKeyName=<YOUR_EC2_KEY_NAME>
```

Inspect outputs to get `CodeCommitCloneUrlHttp` and `ArtifactBucketName`:
```bash
aws cloudformation describe-stacks \
  --region ap-southeast-2 \
  --stack-name nt548-lab2-bootstrap \
  --query "Stacks[0].Outputs" --output table
```

### 2.4 Trigger the Pipeline via CodeCommit
Push this repository to the provisioned CodeCommit `main` branch:
```bash
git remote add codecommit <CodeCommitCloneUrlHttp>
git push codecommit main
```

EventBridge detects the push to `main` and launches `nt548-lab2-cfn-pipeline`:
1. **Source**: Pulls `main` from CodeCommit.
2. **BuildAndValidate (CodeBuild)**:
   - Runs `cfn-lint` and `aws cloudformation validate-template`.
   - Runs `taskcat test run` in `ap-southeast-2` (deploys temporary test stack with automatic teardown).
   - Packages nested templates (`aws cloudformation package`) into S3 and emits `packaged-template.yaml` + `prod-params.json`.
3. **DeployBaseline**: CloudFormation `CREATE_UPDATE` deploys `nt548-lab2-baseline`.

### 2.5 Verify Câu 2 Deployment
```bash
aws cloudformation describe-stacks \
  --region ap-southeast-2 \
  --stack-name nt548-lab2-baseline \
  --query "Stacks[0].Outputs" --output table
```

---

## Câu 3: Microservices CI/CD with Jenkins, SonarQube, Trivy & Kubernetes

Per `ADR-0001`, Câu 3 runs on the local Docker Desktop **Microservices Runtime** to avoid AWS EKS and EC2 CI hosting costs while using standard portable Kubernetes manifests.

### 3.1 Architecture
- **`task-service`** (`port 8000`, `ClusterIP`): FastAPI backend managing tasks in SQLite (`/data/tasks.db`), exposing `/health`, `/ready`, and `/tasks` CRUD endpoints.
- **`api-gateway`** (`port 8080`, `NodePort 30080`): FastAPI gateway + HTML dashboard (`/`, `/health`, `/ready`, `/api/tasks`) communicating with `http://task-service:8000` over Kubernetes Service DNS.

### 3.2 Run Microservice Unit & Contract Tests Locally
```bash
cd cau3-microservices-cicd/services/task-service
python -m venv .venv && .venv/Scripts/activate   # or source .venv/bin/activate
pip install -r requirements-dev.txt
PYTHONPATH=. pytest -v

cd ../api-gateway
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements-dev.txt
PYTHONPATH=. pytest -v
```

### 3.3 Start the Local Microservices Runtime
Ensure **Docker Desktop** is running with **Kubernetes enabled** (`Settings -> Kubernetes -> Enable Kubernetes`).

```bash
docker compose -f cau3-microservices-cicd/runtime/docker-compose.yml up -d --build
```

Services exposed locally:
- **Jenkins**: `http://localhost:8080` (initial admin password: `docker exec nt548-jenkins cat /var/jenkins_home/secrets/initialAdminPassword`)
- **SonarQube**: `http://localhost:9000` (default login `admin` / `admin`, update password on first login)

### 3.4 Configure Jenkins & SonarQube Integration
1. In **SonarQube** (`http://localhost:9000`):
   - Create a project key `nt548-lab2-microservices` (or use Automatic/Manual setup) and generate a **Project Analysis Token**.
   - Go to **Administration -> Configuration -> Webhooks -> Create** and add:
     - Name: `Jenkins`
     - URL: `http://jenkins:8080/sonarqube-webhook/`
2. In **Jenkins** (`http://localhost:8080`):
   - **Manage Jenkins -> Credentials**: Add a **Secret text** credential (ID: `sonar-token`) holding the SonarQube token.
   - **Manage Jenkins -> System -> SonarQube servers**: Add server named `sonarqube` with URL `http://sonarqube:9000` and select credential `sonar-token`.
   - Create a **Pipeline** job pointing to this Git repository (`main` branch) with Script Path `cau3-microservices-cicd/Jenkinsfile`.

### 3.5 Run & Verify Câu 3 Pipeline
Trigger **Build Now** in Jenkins. The declarative pipeline executes:
1. `Checkout`
2. `Test Microservices` (parallel `pytest` + coverage XML for both services)
3. `SonarQube Scan & Quality Gate` (`sonar-scanner` + `waitForQualityGate abortPipeline: true`)
4. `Build Container Images` (`nt548/task-service:<build>` and `nt548/api-gateway:<build>`)
5. `Trivy Security Scan` (`trivy fs` + `trivy image --severity HIGH,CRITICAL`)
6. `Deploy to Kubernetes` (`kubectl apply` + `rollout status` in namespace `nt548-lab2`)
7. `Post-Deploy Smoke Test` (HTTP checks against `/health`, `/ready`, `/api/tasks`, `/`)

Verify live pods and endpoints from your host machine:
```bash
kubectl -n nt548-lab2 get pods,svc
curl http://localhost:30080/health
curl http://localhost:30080/ready
curl -X POST http://localhost:30080/api/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Verify Lab 2","owner":"student"}'
curl http://localhost:30080/api/tasks
```
Open `http://localhost:30080/` in a browser to inspect the live HTML dashboard.

---

## Cost & Teardown Checklist

Run these steps immediately after verification and screenshot capture so no AWS billing resources remain active:

1. **Câu 1 Teardown**:
   - Run GitHub Actions `workflow_dispatch` with `action=destroy` (or `terraform -chdir=cau1-terraform destroy`).
   - Optionally destroy the remote state bucket after confirming state is empty:
     ```bash
     terraform -chdir=cau1-terraform/bootstrap apply -auto-approve -var="force_destroy=true"
     terraform -chdir=cau1-terraform/bootstrap destroy -auto-approve -var="force_destroy=true"
     ```
2. **Câu 2 Teardown** (strict order):
   ```bash
   # 1. Delete Baseline Infrastructure deployed by CodePipeline
   aws cloudformation delete-stack --region ap-southeast-2 --stack-name nt548-lab2-baseline
   aws cloudformation wait stack-delete-complete --region ap-southeast-2 --stack-name nt548-lab2-baseline

   # 2. Empty versioned S3 artifact bucket before deleting Pipeline Bootstrap
   BUCKET=$(aws cloudformation describe-stacks --region ap-southeast-2 --stack-name nt548-lab2-bootstrap \
     --query "Stacks[0].Outputs[?OutputKey=='ArtifactBucketName'].OutputValue" --output text)
   aws s3api list-object-versions --bucket "$BUCKET" --output json \
     --query '{Objects: Versions[].{Key:Key,VersionId:VersionId}}' > /tmp/versions.json
   aws s3api delete-objects --bucket "$BUCKET" --delete file:///tmp/versions.json || true
   aws s3 rm "s3://${BUCKET}" --recursive

   # 3. Delete Pipeline Bootstrap stack
   aws cloudformation delete-stack --region ap-southeast-2 --stack-name nt548-lab2-bootstrap
   ```
3. **Câu 3 Teardown**:
   ```bash
   kubectl delete -f cau3-microservices-cicd/k8s/
   docker compose -f cau3-microservices-cicd/runtime/docker-compose.yml down -v
   ```
