-- Additive schema for the public Madrid contract dataset.
-- Does not alter compras, favoritos_compras, or existing policies.

create table if not exists public.contratos_madrid (
    registration_id text primary key,
    expediente_raw text,
    source_file_year smallint not null
        check (source_file_year between 2023 and 2026),
    contract_type text not null,
    center_section text,
    contracting_body text,
    object_description text not null,
    description_normalised text not null,
    tender_amount_gross_eur numeric(18, 2),
    award_amount_gross_eur numeric(18, 2) not null
        check (award_amount_gross_eur >= 0),
    award_currency char(3) not null
        check (award_currency = 'EUR'),
    award_date date not null,
    duration_raw text,
    registration_date date,
    is_training_eligible boolean not null,
    source_dataset text not null,
    source_url text not null,
    source_sha256 text not null
        check (length(source_sha256) = 64),
    extracted_at timestamptz not null,
    imported_at timestamptz not null default now()
);

create index if not exists contratos_madrid_type_date_idx
    on public.contratos_madrid (contract_type, award_date desc);
create index if not exists contratos_madrid_eligible_date_idx
    on public.contratos_madrid (is_training_eligible, award_date desc);

alter table public.contratos_madrid enable row level security;

grant select on public.contratos_madrid to anon, authenticated;
grant insert, update, select on public.contratos_madrid to service_role;

do $$
begin
    if not exists (
        select 1
        from pg_policies
        where schemaname = 'public'
          and tablename = 'contratos_madrid'
          and policyname = 'contratos_madrid_public_read'
    ) then
        create policy contratos_madrid_public_read
            on public.contratos_madrid
            for select
            to anon, authenticated
            using (true);
    end if;
end
$$;
