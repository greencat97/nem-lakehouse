with source as (
    select * from {{ source('aemo', 'dispatch_price') }}
),

market_price as (
    -- intervention = 1 rows are what-if runs; the market price is intervention = 0
    select * from source
    where intervention = 0
),

renamed as (
    select
        regionid || '|' || strftime(settlementdate - interval 10 hour, '%Y-%m-%dT%H:%M')
            as dispatch_price_key,
        regionid as region_id,
        -- AEMO market time is AEST (UTC+10, no daylight saving) and marks the interval END
        settlementdate - interval 10 hour - interval 5 minute as interval_start_utc,
        settlementdate - interval 10 hour as interval_end_utc,
        settlementdate as interval_end_market_time,
        rrp as rrp_aud_per_mwh,
        price_status,
        _source_file,
        _loaded_at_utc
    from market_price
)

select * from renamed
