with source as (
    select * from {{ source('openmeteo', 'weather_hourly') }}
),

renamed as (
    select
        location || '|' || strftime(time_utc, '%Y-%m-%dT%H:%M') as weather_hour_key,
        location,
        time_utc as observation_time_utc,
        temperature_2m as temperature_c,
        apparent_temperature as apparent_temperature_c,
        wind_speed_10m as wind_speed_kmh,
        cloud_cover as cloud_cover_pct,
        _loaded_at_utc
    from source
)

select * from renamed
