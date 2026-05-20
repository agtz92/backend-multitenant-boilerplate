# Backend — Django + Strawberry GraphQL

Async-first Django application that serves a single GraphQL endpoint and
nothing else. All identity and authorization decisions live in the auth
provider abstraction (`apps/authn/providers/`) so swapping mock auth for
Supabase Auth is a one-line env change.

## Setup

```bash
uv sync                                  # creates .venv and installs deps
cp .env.example .env.local               # or rely on the committed .env.local
python manage.py migrate
python manage.py seed_demo               # creates demo tenants / users
python manage.py runserver               # http://localhost:8000
```

GraphiQL is at <http://localhost:8000/graphql/>.

Health check: <http://localhost:8000/health/>.

## Apps

| App                | Responsibility                                        |
|--------------------|-------------------------------------------------------|
| `apps.core`        | Abstract base models, `TenantAwareManager`, `tenant_context` ContextVars, `seed_demo` command |
| `apps.users`       | `User` model (PK is the auth provider's `sub`)        |
| `apps.tenants`     | `Tenant` model + slug validation                      |
| `apps.memberships` | `Membership` join table + role enum                   |
| `apps.authn`       | `JWTAuthenticationMiddleware`, `LocalCredential` model, auth provider strategy |
| `apps.realtime`    | Channels routing + `pubsub.publish/subscribe` (no-op when flag is off) |
| `graphql_api`      | Strawberry schema, context builder, permissions, resolvers |

## Auth providers

```
apps/authn/providers/
├── base.py        # AuthProvider Protocol + dataclasses
├── local.py       # HS256, password in LocalCredential — dev only
└── supabase.py    # RS256/JWKS, REST calls to Supabase Auth — production
```

`get_auth_provider()` picks one based on `AUTH_PROVIDER`. Everything else
depends on the protocol, not the concrete class.

## Tenant isolation

Two layers:

1. **Application layer (Django).** Every model that owns a `tenant`
   foreign key uses `TenantAwareManager` (`apps/core/managers.py`). It reads
   the active tenant from `apps.core.tenant_context` and filters
   automatically. The GraphQL context sets the ContextVar at the start of
   each request (see `graphql_api/context.py`).
2. **Database layer (RLS).** When you point this at Supabase, the
   migrations under `supabase/migrations/` enable RLS on every table and
   key all policies off `auth.uid()` + the `memberships` table. RLS is
   defense in depth — see comments inside the SQL files.

## Subscriptions

Behind `ENABLE_REALTIME=true`:

- Daphne handles both HTTP and WebSocket on the same port.
- `apps/realtime/routing.py` mounts a `GraphQLWSConsumer` at
  `ws://…/graphql/`.
- Mutations publish via `apps.realtime.pubsub.publish(group, type, payload)`.
- The `membershipChanged(tenantSlug)` field in `graphql_api/subscriptions.py`
  shows the full pattern: subscribe to a tenant-specific group, yield typed
  events. Add more by following the same shape.

If you don't need it, leave the flag off — the schema is built without the
subscription type and Channels is not in `INSTALLED_APPS`.

## Tests

```bash
pytest                               # all tests
pytest tests/test_tenant_isolation.py
pytest -k "graphql_flow"
```

`tests/conftest.py` ships a `graphql()` helper that posts against the real
view, so the full middleware → context → resolver path is exercised.

## Production checklist

- Set `APP_ENV=production`, `DJANGO_DEBUG=false`, a real `DJANGO_SECRET_KEY`.
- `AUTH_PROVIDER=supabase` with `SUPABASE_URL`, `SUPABASE_ANON_KEY`,
  `SUPABASE_JWT_AUDIENCE=authenticated`.
- `DATABASE_URL` → your Supabase Postgres pool URL.
- `CORS_ALLOWED_ORIGINS` → comma-separated list of your Vercel domains.
- Apply `supabase/migrations/…_rls_policies.sql` after migrations land.
