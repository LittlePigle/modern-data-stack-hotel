with source as (

    select * from {{ source('raw_hotel', 'rooms') }}

),

cleaned as (

    select
        room_id,
        hotel_id,
        room_number,
        room_type,
        capacity,
        -- Очищення цін: від'ємні та нульові значення з Raw-шару недопустимі
        greatest(coalesce(base_price, 0), 0)::numeric(10, 2) as base_price,
        coalesce(is_active, true)                          as is_active
    from source
    where room_id is not null
      and hotel_id is not null

)

select * from cleaned
