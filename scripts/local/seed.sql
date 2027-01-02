-- Seeded identities and roles exist only in the disposable/local test harness.
insert into public.profiles(id,display_name) values
 ('00000000-0000-0000-0000-000000000001','Local Player A'),
 ('00000000-0000-0000-0000-000000000002','Local Player B')
on conflict do nothing;
insert into private.governance_roles(user_id,role_name,granted_by) values
 ('00000000-0000-0000-0000-000000000003','reviewer','00000000-0000-0000-0000-000000000003'),
 ('00000000-0000-0000-0000-000000000004','adjudicator','00000000-0000-0000-0000-000000000004')
on conflict do nothing;

insert into private.role_grants(user_id,role_name,granted_by,grant_reason) values
 ('00000000-0000-0000-0000-000000000003','reviewer','00000000-0000-0000-0000-000000000005','Local harness reviewer role'),
 ('00000000-0000-0000-0000-000000000004','adjudicator','00000000-0000-0000-0000-000000000005','Local harness adjudicator role'),
 ('00000000-0000-0000-0000-000000000005','administrator','00000000-0000-0000-0000-000000000005','Local harness administrator role')
on conflict do nothing;
