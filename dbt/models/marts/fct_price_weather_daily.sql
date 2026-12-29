with prices as (
    select * from {{ ref('int_dispatch_price_flagged') }}
),

regions as (
    select * from {{ ref('nem_regions') }}
),

weather as (
    select * from {{ ref('stg_openmeteo__weather_hourly') }}
),

daily_prices as (
    select
        region_id,
        market_date,
        count(*) as interval_count,
        avg(rrp_aud_per_mwh) as mean_rrp_aud_per_mwh,
        min(rrp_aud_per_mwh) as min_rrp_aud_per_mwh,
        max(rrp_aud_per_mwh) as max_rrp_aud_per_mwh,
        count(*) filter (where is_price_spike) as spike_interval_count
    from prices
    group by 1, 2
),

daily_weather as (
    select
        location,
        -- AEST date of the hour, so weather days line up with market days
        cast(observation_time_utc + interval 10 hour as date) as market_date,
        max(temperature_c) as max_temperature_c,
        avg(temperature_c) as mean_temperature_c,
        max(apparent_temperature_c) as max_apparent_temperature_c,
        avg(wind_speed_kmh) as mean_wind_speed_kmh,
        avg(cloud_cover_pct) as mean_cloud_cover_pct
    from weather
    group by 1, 2
),

final as (
    select
        daily_prices.region_id || '|' || strftime(daily_prices.market_date, '%Y-%m-%d')
            as price_weather_day_key,
        daily_prices.region_id,
        daily_prices.market_date,
        daily_prices.interval_count,
        daily_prices.mean_rrp_aud_per_mwh,
        daily_prices.min_rrp_aud_per_mwh,
        daily_prices.max_rrp_aud_per_mwh,
        daily_prices.spike_interval_count,
        daily_weather.max_temperature_c,
        daily_weather.mean_temperature_c,
        daily_weather.max_apparent_temperature_c,
        daily_weather.mean_wind_speed_kmh,
        daily_weather.mean_cloud_cover_pct
    from daily_prices
    inner join regions
        on daily_prices.region_id = regions.region_id
    left join daily_weather
        on regions.weather_location = daily_weather.location
        and daily_prices.market_date = daily_weather.market_date
)

select * from final
