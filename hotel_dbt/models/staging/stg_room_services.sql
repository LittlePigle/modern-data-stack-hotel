with source as (

    select * from {{ source('raw_hotel', 'room_services_ordered') }}

),

cleaned as (

    select
        order_id,
        reservation_id,
        guest_id,
        room_id,
        trim(service_name)                          as service_name,
        greatest(coalesce(quantity, 1), 1)          as quantity,
        -- 4% записів у Raw-шарі мають NULL у ціні: підставляємо 0 та позначаємо прапорцем
        coalesce(unit_price, 0)::numeric(10, 2)     as unit_price,
        (unit_price is null)                        as is_price_imputed,
        cast(ordered_at as timestamp)               as ordered_at
    from source
    where order_id is not null

)

select * from cleaned
