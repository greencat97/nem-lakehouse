with prices as (
    select * from {{ ref('int_dispatch_price_flagged') }}
),

regions as (
    select * from {{ ref('nem_regions') }}
),

weather as (
    select * from {{ ref('stg_openmeteo__weather_hourly') }}
),

hourly_prices as (
    select
        region_id,
        -- bucket by interval START, so the 00:05 interval belongs to the 00:00 hour (ADR 0002)
        date_trunc('hour', interval_start_utc) as hour_start_utc,
        count(*) as interval_count,
        avg(rrp_aud_per_mwh) as mean_rrp_aud_per_mwh,
        min(rrp_aud_per_mwh) as min_rrp_aud_per_mwh,
        max(rrp_aud_per_mwh) as max_rrp_aud_per_mwh,
        count(*) filter (where is_price_spike) as spike_interval_count
    from prices
    group by 1, 2
),

joined as (
    select
        hourly_prices.region_id || '|' || strftime(hourly_prices.hour_start_utc, '%Y-%m-%dT%H:%M')
            as price_weather_hour_key,
        hourly_prices.region_id,
        hourly_prices.hour_start_utc,
        hourly_prices.interval_count,
        hourly_prices.mean_rrp_aud_per_mwh,
        hourly_prices.min_rrp_aud_per_mwh,
        hourly_prices.max_rrp_aud_per_mwh,
        hourly_prices.spike_interval_count,
        regions.weather_location,
        weather.temperature_c,
        weather.apparent_temperature_c,
        weather.wind_speed_kmh,
        weather.cloud_cover_pct
    from hourly_prices
    inner join regions
        on hourly_prices.region_id = regions.region_id
    left join weather
        on regions.weather_location = weather.location
        and hourly_prices.hour_start_utc = weather.observation_time_utc
)

select * from joined
