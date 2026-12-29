with prices as (
    select * from {{ ref('stg_aemo__dispatch_price') }}
),

settings as (
    select * from {{ ref('market_price_settings') }}
),

dated as (
    select
        *,
        -- market date = AEST calendar date of the interval START (matches dim_date)
        cast(interval_end_market_time - interval 5 minute as date) as market_date
    from prices
),

flagged as (
    select
        dated.dispatch_price_key,
        dated.region_id,
        dated.market_date,
        dated.interval_start_utc,
        dated.interval_end_utc,
        dated.rrp_aud_per_mwh,
        dated.price_status,
        settings.financial_year,
        settings.market_price_cap_aud_per_mwh,
        settings.market_floor_price_aud_per_mwh,
        settings.spike_threshold_aud_per_mwh,
        dated.rrp_aud_per_mwh > settings.spike_threshold_aud_per_mwh as is_price_spike
    from dated
    -- left join so a missing settings row shows up as a failing not_null test, not lost rows
    left join settings
        on dated.market_date between settings.valid_from_date and settings.valid_to_date
)

select * from flagged
