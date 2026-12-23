begin;
select plan(18);

select ok(
  not has_table_privilege('anon', 'public.user_preferences', 'select'),
  'anon cannot read user preferences'
);
select ok(
  not has_table_privilege('anon', 'public.connected_accounts', 'select'),
  'anon cannot read connected accounts'
);
select ok(
  not has_table_privilege('anon', 'public.reminders', 'select'),
  'anon cannot read reminders'
);
select ok(
  not has_table_privilege('anon', 'public.approval_requests', 'select'),
  'anon cannot read approval requests'
);
select ok(
  not has_table_privilege('anon', 'public.activity_events', 'select'),
  'anon cannot read activity events'
);
select ok(
  not has_table_privilege('anon', 'public.briefing_runs', 'select'),
  'anon cannot read briefing runs'
);

select ok(
  has_table_privilege('authenticated', 'public.user_preferences', 'select,insert,update,delete'),
  'authenticated users have preference CRUD grants'
);
select ok(
  has_table_privilege('authenticated', 'public.connected_accounts', 'select')
  and not has_table_privilege('authenticated', 'public.connected_accounts', 'insert,update,delete'),
  'authenticated users can only read connection metadata'
);
select ok(
  has_table_privilege('authenticated', 'public.reminders', 'select,insert,update,delete'),
  'authenticated users have reminder CRUD grants'
);
select ok(
  has_table_privilege('authenticated', 'public.approval_requests', 'select')
  and not has_table_privilege('authenticated', 'public.approval_requests', 'insert,update,delete'),
  'authenticated users can only read approval requests'
);
select ok(
  has_table_privilege('authenticated', 'public.activity_events', 'select')
  and not has_table_privilege('authenticated', 'public.activity_events', 'insert,update,delete'),
  'authenticated users can only read activity events'
);
select ok(
  has_table_privilege('authenticated', 'public.briefing_runs', 'select')
  and not has_table_privilege('authenticated', 'public.briefing_runs', 'insert,update,delete'),
  'authenticated users can only read briefing runs'
);

select ok(has_table_privilege('service_role', 'public.user_preferences', 'select,insert,update,delete'), 'service role can access preferences');
select ok(has_table_privilege('service_role', 'public.connected_accounts', 'select,insert,update,delete'), 'service role can access connection metadata');
select ok(has_table_privilege('service_role', 'public.reminders', 'select,insert,update,delete'), 'service role can access reminders');
select ok(has_table_privilege('service_role', 'public.approval_requests', 'select,insert,update,delete'), 'service role can access approvals');
select ok(has_table_privilege('service_role', 'public.activity_events', 'select,insert,update,delete'), 'service role can write activity events');
select ok(has_table_privilege('service_role', 'public.briefing_runs', 'select,insert,update,delete'), 'service role can manage briefing runs');

select * from finish();
rollback;
