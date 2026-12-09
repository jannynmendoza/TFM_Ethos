-- Proposed additive schema only; not applied to Supabase.
-- Existing tables are intentionally untouched.

create table if not exists public.contratos_publicos_es (
    contract_key text primary key,
    source_dataset text not null,
    contract_folder_id text not null,
    award_contract_id text,
    award_lot_id text,
    source_entry_id text,
    title text,
    buyer_name text,
    cpv_codes text[] not null default '{}',
    contract_type_code text,
    status_code text,
    result_code text,
    location_country_code text,
    award_date date,
    awardee_name text,
    award_amount_net numeric(18, 2),
    award_currency_net text,
    award_amount_gross numeric(18, 2),
    award_currency_gross text,
    duration_value numeric(18, 4),
    duration_unit text,
    source_url text,
    source_updated_at timestamptz,
    imported_at timestamptz not null default now(),
    deleted_at timestamptz,
    constraint placsp_currency_net_length
        check (award_currency_net is null or length(award_currency_net) = 3),
    constraint placsp_currency_gross_length
        check (award_currency_gross is null or length(award_currency_gross) = 3)
);

alter table public.contratos_publicos_es
    add column if not exists award_lot_id text;

create index if not exists contratos_publicos_es_award_date_idx
    on public.contratos_publicos_es (award_date desc);
create index if not exists contratos_publicos_es_cpv_codes_idx
    on public.contratos_publicos_es using gin (cpv_codes);

create table if not exists public.placsp_sync_state (
    dataset_key text primary key,
    next_cursor text,
    feed_updated_at timestamptz,
    last_synced_at timestamptz
);

alter table public.contratos_publicos_es enable row level security;
alter table public.placsp_sync_state enable row level security;

grant select on public.contratos_publicos_es to authenticated;

do $$
begin
    if not exists (
        select 1
        from pg_policies
        where schemaname = 'public'
          and tablename = 'contratos_publicos_es'
          and policyname = 'contratos_publicos_es_authenticated_read'
    ) then
        create policy contratos_publicos_es_authenticated_read
            on public.contratos_publicos_es
            for select
            to authenticated
            using (deleted_at is null);
    end if;
end
$$;

-- No client write policies are created. The server-side sync uses a secret
-- key from its environment; it must never be embedded in the web client.
