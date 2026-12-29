with hourly as (
    select * from {{ ref('int_price_weather_hourly') }}
),

final as (
    select
        price_weather_hour_key,
        region_id,
        hour_start_utc,
        -- AEST market date of the hour, for joining to dim_date
        cast(hour_start_utc + interval 10 hour as date) as market_date,
        interval_count,
        mean_rrp_aud_per_mwh,
        min_rrp_aud_per_mwh,
        max_rrp_aud_per_mwh,
        spike_interval_count,
        temperature_c,
        apparent_temperature_c,
        wind_speed_kmh,
        cloud_cover_pct
    from hourly
)

select * from final
