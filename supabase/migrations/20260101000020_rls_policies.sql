-- =============================================================================
-- Row-Level Security policies (defense in depth).
--
-- These policies are NOT the primary tenant-isolation layer — Django filters
-- every query by ``tenant_id`` via ``TenantAwareManager``. RLS is here to:
--   * block any direct SQL access (Supabase Studio, REST, direct connection)
--     that bypasses Django.
--   * make accidental cross-tenant joins from Django fail closed.
--
-- All policies key off ``auth.uid()`` and the ``memberships`` table.
--
-- IMPORTANT: Django connects with its own role (NOT ``authenticated``), and
-- by default Django's role bypasses RLS. To exercise these policies you
-- must run the Django role as a non-superuser and add ``set role
-- authenticated`` semantics, OR rely on Supabase's PostgREST / direct
-- client connections only. See README for the production deployment guide.
-- =============================================================================

alter table public.users       enable row level security;
alter table public.tenants     enable row level security;
alter table public.memberships enable row level security;

-- ---- users -----------------------------------------------------------------
drop policy if exists users_self_read on public.users;
create policy users_self_read on public.users
    for select
    using (id = auth.uid());

drop policy if exists users_self_update on public.users;
create policy users_self_update on public.users
    for update
    using (id = auth.uid())
    with check (id = auth.uid());


-- ---- tenants ---------------------------------------------------------------
drop policy if exists tenants_member_read on public.tenants;
create policy tenants_member_read on public.tenants
    for select
    using (
        exists (
            select 1 from public.memberships m
            where m.tenant_id = tenants.id and m.user_id = auth.uid()
        )
    );

drop policy if exists tenants_owner_update on public.tenants;
create policy tenants_owner_update on public.tenants
    for update
    using (
        exists (
            select 1 from public.memberships m
            where m.tenant_id = tenants.id
              and m.user_id = auth.uid()
              and m.role = 'owner'
        )
    );

drop policy if exists tenants_authenticated_insert on public.tenants;
create policy tenants_authenticated_insert on public.tenants
    for insert
    with check (auth.uid() is not null);


-- ---- memberships -----------------------------------------------------------
-- A user can read memberships of any tenant they themselves belong to.
drop policy if exists memberships_visible_to_tenant on public.memberships;
create policy memberships_visible_to_tenant on public.memberships
    for select
    using (
        exists (
            select 1 from public.memberships m
            where m.tenant_id = memberships.tenant_id
              and m.user_id = auth.uid()
        )
    );

-- Only owners/admins can insert/update/delete memberships in their tenant.
drop policy if exists memberships_admin_write on public.memberships;
create policy memberships_admin_write on public.memberships
    for all
    using (
        exists (
            select 1 from public.memberships m
            where m.tenant_id = memberships.tenant_id
              and m.user_id = auth.uid()
              and m.role in ('owner', 'admin')
        )
    )
    with check (
        exists (
            select 1 from public.memberships m
            where m.tenant_id = memberships.tenant_id
              and m.user_id = auth.uid()
              and m.role in ('owner', 'admin')
        )
    );


-- =============================================================================
-- TEMPLATE: Apply this pattern to every business table you add.
--
--   alter table public.<your_table> enable row level security;
--   create policy <name> on public.<your_table>
--       for select using (
--           exists (select 1 from public.memberships m
--                   where m.tenant_id = <your_table>.tenant_id
--                     and m.user_id = auth.uid())
--       );
--
-- =============================================================================
