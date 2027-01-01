-- Local PostgreSQL harness only. Mirrors minimal Supabase auth primitives.
create schema if not exists auth;
create schema if not exists private;
create table if not exists auth.users (id uuid primary key);
create or replace function auth.uid() returns uuid language sql stable as $$
  select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$$;
do $$ begin
  if not exists (select 1 from pg_roles where rolname='anon') then create role anon nologin; end if;
  if not exists (select 1 from pg_roles where rolname='authenticated') then create role authenticated nologin; end if;
end $$;
grant usage on schema public, auth to anon, authenticated;
grant execute on function auth.uid() to anon, authenticated;
-- Fixed test identities for the loopback-only API; never production accounts.
insert into auth.users(id) values
 ('00000000-0000-0000-0000-000000000001'),
 ('00000000-0000-0000-0000-000000000002'),
 ('00000000-0000-0000-0000-000000000003'),
 ('00000000-0000-0000-0000-000000000004') on conflict do nothing;
insert into public.profiles(id,display_name) values
 ('00000000-0000-0000-0000-000000000001','Local Player A'),
 ('00000000-0000-0000-0000-000000000002','Local Player B') on conflict do nothing;

-- Reviewer identity exists only in the local simulation harness.
insert into private.governance_roles(user_id,role_name,granted_by)
 values ('00000000-0000-0000-0000-000000000003','reviewer','00000000-0000-0000-0000-000000000003')
 on conflict do nothing;

-- Adjudicator identity exists only in the local simulation harness.
insert into private.governance_roles(user_id,role_name,granted_by)
 values ('00000000-0000-0000-0000-000000000004','adjudicator','00000000-0000-0000-0000-000000000004')
 on conflict do nothing;
