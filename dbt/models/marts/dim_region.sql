with regions as (
    select * from {{ ref('nem_regions') }}
),

final as (
    select
        region_id,
        region_name,
        state
    from regions
)

select * from final
