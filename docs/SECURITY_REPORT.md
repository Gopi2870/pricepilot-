# PricePilot Security Report

## Implemented Controls

1. **Password Security** ([security.py](file:///d:/Price%20pilot/backend/app/core/security.py))
   - Passwords are hashed using `bcrypt` with per-user salts (`rounds=12`). Plaintext passwords are never persisted or logged.
2. **JWT & Refresh Token Rotation** ([auth_service.py](file:///d:/Price%20pilot/backend/app/services/auth_service.py))
   - Short-lived access JWTs (`HS256`) enforce `type="access"`.
   - Refresh tokens are stored as SHA-256 hashes in `refresh_tokens`, rotated on every `/auth/refresh` call, and revoked on `/auth/logout`.
   - One-time email verification and password reset tokens are also stored hashed and marked `consumed_at` upon use.
3. **Role-Based Access Control (RBAC)** ([deps.py](file:///d:/Price%20pilot/backend/app/api/deps.py))
   - `require_roles("admin")` guards all `/api/v1/admin/*` endpoints and affiliate conversion/analytics endpoints.
4. **HTTP Defense-in-Depth Middleware** ([security.py](file:///d:/Price%20pilot/backend/app/middleware/security.py))
   - Enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy`.
   - Sliding-window per-IP rate limiting returns `429` with `Retry-After`.
5. **Audit Trail & Secrets Management**
   - Security-sensitive events (`user.register`, `user.login`, `user.logout`, `subscription.upgrade`, `admin.user_update`, `admin.store_update`) are recorded in `audit_logs`.
   - AWS Terraform IaC ([ecs.tf](file:///d:/Price%20pilot/infrastructure/aws/terraform/ecs.tf), [rds.tf](file:///d:/Price%20pilot/infrastructure/aws/terraform/rds.tf)) references AWS Secrets Manager ARNs and enables encryption at rest for RDS and ElastiCache Redis.
