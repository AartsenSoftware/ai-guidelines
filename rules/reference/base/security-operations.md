# Security and operations reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## BASE-SEC-003

`.env` stays local; `.env.example` is committed as the template.

```bash
# .env (local only - NEVER commit)
DATABASE_URL=postgresql://localhost/myapp_dev
STRIPE_API_KEY=sk_test_12345

# .env.example (commit as template)
DATABASE_URL=postgresql://user:password@localhost/dbname
STRIPE_API_KEY=your_stripe_key_here
```

```text
# .gitignore
.env
.env.local
.env.*.local
!.env.example
```

## BASE-SEC-004

```python
# Never
API_KEY = "sk_live_abc123xyz789"

# Always: from the environment, and fail when it is missing
API_KEY = os.getenv('API_KEY')
if not API_KEY:
    raise ValueError('API_KEY not set')

# AWS Secrets Manager
def get_secret(secret_name):
    client = boto3.client('secretsmanager')
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response['SecretString'])
```

In a pipeline, mask a secret that was read from the secret manager:

```yaml
- run: |
    DB_PASSWORD=$(aws secretsmanager get-secret-value \
      --secret-id prod/database/password \
      --query SecretString --output text)
    echo "::add-mask::$DB_PASSWORD"
    echo "DB_PASSWORD=$DB_PASSWORD" >> $GITHUB_ENV
```

## BASE-SEC-005

```python
# Best: IAM role, no credentials in code or configuration
s3 = boto3.client('s3')
```

```yaml
- uses: aws-actions/configure-aws-credentials@v2
  with:
    role-to-assume: arn:aws:iam::123456789012:role/GitHubActionsRole
    aws-region: us-east-1
```

## BASE-SEC-006

```yaml
jobs:
  deploy-dev:
    environment: development
    steps:
      - uses: aws-actions/configure-aws-credentials@v2
        with:
          role-to-assume: ${{ secrets.DEV_AWS_ROLE }}

  deploy-prod:
    environment: production
    steps:
      - uses: aws-actions/configure-aws-credentials@v2
        with:
          role-to-assume: ${{ secrets.PROD_AWS_ROLE }}
```

## BASE-SEC-024

Entry points reachable over a network include API endpoints, web pages, webhooks and message
handlers. An entry point that must be public is one that cannot work behind authentication, such
as a login endpoint or a health check that a load balancer calls.

## BASE-SEC-033

A CI/CD role that may only read and write one deployment bucket:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:PutObject", "s3:GetObject"],
    "Resource": "arn:aws:s3:::deployment-bucket/*"
  }]
}
```

## BASE-SEC-039

```bash
aws secretsmanager create-secret \
  --name prod/api-key \
  --secret-string "super-secret-value" \
  --kms-key-id arn:aws:kms:us-east-1:123456789012:key/12345678
```

## BASE-SEC-047

```text
Bad:  "Database connection failed at server 10.0.0.5:5432 with user admin_user"
Good: "Service temporarily unavailable"
```

## BASE-SEC-064

```yaml
- run: npm audit --audit-level=high
- uses: snyk/actions/node@master
  env:
    SNYK_TOKEN: ${{ secrets.SNYK_TOKEN }}
```

## BASE-SEC-065

```yaml
- uses: github/codeql-action/analyze@v2
- uses: sonarsource/sonarqube-scan-action@master
  env:
    SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
```

## BASE-SEC-067

```yaml
- run: docker build -t myapp:${{ github.sha }} .
- uses: aquasecurity/trivy-action@master
  with:
    image-ref: myapp:${{ github.sha }}
    severity: 'CRITICAL,HIGH'
    exit-code: '1'
```

## BASE-SEC-075

```text
config/
  default.yml       # Base defaults
  development.yml   # Dev overrides
  test.yml          # Test overrides
  staging.yml       # Staging overrides
  production.yml    # Production overrides
```

```python
def load_config():
    env = os.environ.get('APP_ENV', 'development')

    with open('config/default.yml') as f:
        config = yaml.safe_load(f)

    env_path = f'config/{env}.yml'
    if Path(env_path).exists():
        with open(env_path) as f:
            config = deep_merge(config, yaml.safe_load(f))

    # Environment variables override everything
    config['database']['url'] = os.environ.get('DATABASE_URL', config['database']['url'])
    config['api']['key'] = os.environ['API_KEY']  # Required

    return config
```

## BASE-SEC-076

```python
class Settings(BaseSettings):
    database_url: str
    log_level: str
    api_timeout: int = Field(ge=1, le=300)

    @validator('log_level')
    def validate_log_level(cls, v):
        if v.lower() not in ['debug', 'info', 'warning', 'error']:
            raise ValueError(f'Invalid log_level: {v}')
        return v.lower()

try:
    settings = Settings()
except Exception as e:
    print(f"Configuration error: {e}")
    sys.exit(1)
```

## BASE-SEC-077

Validated on load, so a missing or invalid value stops the application at startup.

```python
from pydantic_settings import BaseSettings
from pydantic import Field, PostgresDsn

class Settings(BaseSettings):
    database_url: PostgresDsn
    stripe_api_key: str
    debug: bool = False
    log_level: str = Field(default="info", pattern="^(debug|info|warning|error)$")
    api_timeout: int = Field(default=30, ge=1, le=300)

settings = Settings()
```

```typescript
import { z } from 'zod';

const configSchema = z.object({
  DATABASE_URL: z.string().url(),
  STRIPE_API_KEY: z.string().min(1),
  LOG_LEVEL: z.enum(['debug', 'info', 'warning', 'error']).default('info'),
});

export const config = configSchema.parse(process.env);
```

## BASE-SEC-078

```python
def test_valid_config(monkeypatch):
    monkeypatch.setenv('DATABASE_URL', 'postgresql://localhost/test')
    monkeypatch.setenv('API_KEY', 'test-key')
    settings = Settings()
    assert settings.database_url == 'postgresql://localhost/test'

def test_missing_required_field(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    with pytest.raises(ValueError):
        Settings()

def test_invalid_value(monkeypatch):
    monkeypatch.setenv('API_TIMEOUT', '-1')
    with pytest.raises(ValueError):
        Settings()
```
