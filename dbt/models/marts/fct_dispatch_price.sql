with flagged as (
    select * from {{ ref('int_dispatch_price_flagged') }}
),

final as (
    select
        dispatch_price_key,
        region_id,
        market_date,
        interval_start_utc,
        interval_end_utc,
        rrp_aud_per_mwh,
        price_status,
        is_price_spike
    from flagged
)

select * from final
