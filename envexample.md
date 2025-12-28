# 이 파일은 예시입니다. 실제 키/시크릿을 저장하거나 커밋하지 마세요.

# 복사해서 환경변수로 사용 가능한 "KEY=VALUE" 형식입니다.

############################################

# App

############################################

# development | staging | production

ENVIRONMENT="development"

############################################

# LLM Provider (필수)

############################################

# azure_openai | openai

LLM_PROVIDER="azure_openai"

############################################

# Azure Microsoft Foundry (Azure OpenAI)

# (LLM_PROVIDER=azure_openai 일 때 필요)

############################################

# 예: https://{resource-name}.openai.azure.com/

AZURE_OPENAI_ENDPOINT="https://<your-resource-name>.openai.azure.com/"

AZURE_OPENAI_API_KEY="...azure-openai-key..."

# 예: 2024-02-15-preview, 2024-06-01 등(리소스/SDK에 맞춰 선택)

AZURE_OPENAI_API_VERSION="2024-06-01"

# Azure Portal/Foundry에서 만든 deployment name

AZURE_OPENAI_CHAT_DEPLOYMENT="gpt-4o-mini-chat"

############################################

# OpenAI

# (LLM_PROVIDER=openai 일 때 필요)

############################################

OPENAI_API_KEY="sk-...real-key..."

# 기본값: gpt-4o-mini

OPENAI_MODEL="gpt-4o-mini"

############################################

# LangChain / LangSmith (선택)

############################################

LANGCHAIN_TRACING_V2="false"
LANGCHAIN_ENDPOINT="https://api.smith.langchain.com"

############################################

# Google OAuth (필수)

############################################

GOOGLE_CLIENT_ID="...apps.googleusercontent.com"
GOOGLE_CLIENT_SECRET="...client-secret..."

# 기본값: http://localhost:8501

GOOGLE_REDIRECT_URI="http://localhost:8501"

# 허용 도메인 제한(선택)

# - 미설정(빈 값/미지정): 어떤 Google 계정이든 로그인 허용

# - 설정: 해당 도메인만 허용 ("@company.com" 또는 "company.com" 둘 다 가능)

#ALLOWED_DOMAIN="company.com"

############################################

# Upload / Agent Defaults (선택)

############################################

# 기본값: 500 (MB)

MAX_UPLOAD_MB="500"

# 기본값: 3

AGENT_MAX_RETRIES="3"

# 기본값: 30 (minutes)

CACHE_TTL_MINUTES="30"

############################################

# Logging (선택)

############################################

LOG_LEVEL="INFO"

############################################

# (선택) Entra ID (Managed Identity) 인증 예시

# 현재 구현은 Key 기반(AZURE_OPENAI_API_KEY) 사용.

############################################

#AZURE_TENANT_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
#AZURE_CLIENT_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
#AZURE_CLIENT_SECRET="...client-secret..."

############################################

# 운영 환경 참고 예시

############################################

#ENVIRONMENT="production"
#GOOGLE_REDIRECT_URI="https://<your-domain>/"
