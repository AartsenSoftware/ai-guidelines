# Advanced practices reference

Adapted from [centralized-rules](https://github.com/PaulDuvall/centralized-rules) by Paul Duvall (MIT licence).

## BASE-ADV-002

```yaml
jobs:
  lint:
    steps:
      - run: npm run lint  # Fast

  unit-tests:
    needs: lint
    steps:
      - run: npm test  # Medium

  integration-tests:
    needs: unit-tests
    steps:
      - run: npm run test:integration  # Slow
```

## BASE-ADV-017

```bash
# Build in CI
docker build -t myapp:$VERSION .
docker push registry/myapp:$VERSION

# Deploy to dev (same artifact)
kubectl set image deployment/app app=registry/myapp:$VERSION

# Promote to prod (same artifact)
kubectl set image deployment/app app=registry/myapp:$VERSION -n production
```

## BASE-ADV-018

```dockerfile
# Build stage
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build

# Runtime stage (smaller)
FROM node:18-alpine
WORKDIR /app
COPY --from=builder /app/dist ./dist
COPY --from=builder /app/node_modules ./node_modules
CMD ["node", "dist/main.js"]
```

## BASE-ADV-025

```yaml
# Kubernetes canary with Argo Rollouts
apiVersion: argoproj.io/v1alpha1
kind: Rollout
spec:
  replicas: 10
  strategy:
    canary:
      steps:
        - setWeight: 10
        - pause: {duration: 5m}
        - setWeight: 50
        - pause: {duration: 5m}
        - setWeight: 100
```

## BASE-ADV-026

```yaml
- name: Deploy new version
  id: deploy
  run: ./deploy.sh v${{ github.run_number }}

- name: Run smoke tests
  id: smoke
  run: ./smoke-tests.sh
  continue-on-error: true

- name: Rollback on failure
  if: steps.smoke.outcome == 'failure'
  run: ./rollback.sh
```

## BASE-ADV-036

```bash
# Bad: SSH and modify
ssh ec2-instance "apt-get update"

# Good: Build new AMI and replace
packer build ami.json
terraform apply
```

## BASE-ADV-041

```bash
# 1. Plan changes (dry run)
terraform plan -out=tfplan

# 2. Review changes carefully

# 3. Apply changes
terraform apply tfplan

# 4. Verify
terraform show
```

## BASE-ADV-046

```markdown
# Runbook: [Problem]

## Symptoms
- List observable symptoms

## Impact
- User impact, severity level

## Diagnosis
- Commands to identify root cause

## Mitigation
- Steps to resolve immediately

## Prevention
- Long-term fixes
```

## BASE-ADV-069

```yaml
groups:
  - name: api_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }}% for {{ $labels.endpoint }}"

      - alert: SlowResponseTime
        expr: histogram_quantile(0.95, http_request_duration_seconds) > 1
        for: 10m
        labels:
          severity: high
        annotations:
          summary: "Slow API responses"
          description: "p95 latency is {{ $value }}s"
```

## BASE-ADV-076

```python
from sqlalchemy import event
import time

@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    conn.info.setdefault('query_start_time', []).append(time.time())

@event.listens_for(Engine, "after_cursor_execute")
def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    total = time.time() - conn.info['query_start_time'].pop(-1)
    if total > 1.0:
        logging.warning(f"Slow query ({total:.2f}s): {statement}")
    metrics.histogram('database.query_time', total * 1000)
```

## BASE-ADV-091

```python
from functools import wraps
import redis

redis_client = redis.Redis()

def rate_limit(max_requests: int, window_seconds: int):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user_id = get_current_user_id() or request.remote_addr
            key = f"rate_limit:{func.__name__}:{user_id}"
            current = redis_client.incr(key)
            if current == 1:
                redis_client.expire(key, window_seconds)
            if current > max_requests:
                return jsonify({'error': 'Rate limit exceeded',
                              'retry_after': redis_client.ttl(key)}), 429
            return func(*args, **kwargs)
        return wrapper
    return decorator
```

## BASE-ADV-094

```python
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def create_http_session():
    session = requests.Session()
    retry = Retry(total=3, backoff_factor=0.3, status_forcelist=[500, 502, 503, 504])
    session.mount('http://', HTTPAdapter(max_retries=retry))
    session.mount('https://', HTTPAdapter(max_retries=retry))
    return session

# Usage
session = create_http_session()
response = session.get('https://api.example.com/data', timeout=10)
```

## BASE-ADV-098

```markdown
## Hypothesis

**Steady State:** System serves requests with 200ms p95 latency and 99.9% success rate

**Experiment:** Terminate 1 random EC2 instance in the cluster

**Expected Result:** System continues serving requests with < 300ms p95 latency and > 99.5% success rate

**Blast Radius:** Single availability zone, 10% of traffic
```

```markdown
## Chaos Experiment: Database Failover

**Question:** What happens if our primary database fails?

**Hypothesis:**
- System will automatically failover to replica database
- Failover completes within 30 seconds
- Total error rate spike < 1% during failover

**Success Criteria:**
- [ ] Failover completes < 30 seconds
- [ ] No data loss
- [ ] Error rate returns to baseline within 1 minute
- [ ] No manual intervention required
```
