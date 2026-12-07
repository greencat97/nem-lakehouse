with prices as (
    select * from {{ ref('stg_aemo__dispatch_price') }}
),

bounds as (
    -- market date = AEST calendar date of the interval START
    select
        min(cast(interval_end_market_time - interval 5 minute as date)) as first_date,
        max(cast(interval_end_market_time - interval 5 minute as date)) as last_date
    from prices
),

dates as (
    select cast(unnest(generate_series(first_date, last_date, interval 1 day)) as date) as market_date
    from bounds
),

with_fy as (
    select
        market_date,
        case when month(market_date) >= 7 then year(market_date) else year(market_date) - 1 end
            as fy_start_year
    from dates
),

final as (
    select
        market_date,
        isodow(market_date) as day_of_week,
        dayname(market_date) as day_name,
        isodow(market_date) in (6, 7) as is_weekend,
        month(market_date) as month_number,
        cast(fy_start_year as varchar) || '-' || right(cast(fy_start_year + 1 as varchar), 2)
            as financial_year
    from with_fy
)

select * from final
