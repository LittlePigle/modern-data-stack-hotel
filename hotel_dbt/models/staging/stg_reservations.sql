with source as (

    select * from {{ source('raw_hotel', 'reservations') }}

),

cleaned as (

    select
        reservation_id,
        guest_id,
        room_id,
        hotel_id,
        cast(check_in_date as date)   as check_in_date,
        cast(check_out_date as date)  as check_out_date,
        -- Якщо nights у джерелі відсутні або некоректні — рахуємо з дат
        greatest(
            coalesce(nights, (check_out_date - check_in_date)),
            1
        )                             as nights,
        greatest(coalesce(adults, 1), 1)   as adults,
        coalesce(children, 0)              as children,
        round(coalesce(rate_per_night, 0)::numeric, 2) as rate_per_night,
        lower(trim(status))                as status,
        cast(created_at as timestamp)      as created_at
    from source
    where reservation_id is not null
      and guest_id is not null
      and room_id is not null

)

select * from cleaned
