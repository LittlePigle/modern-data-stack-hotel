{{ config(materialized='table') }}

with stg_reservations as (

    select * from {{ ref('stg_reservations') }}

),

stg_guests as (

    select guest_id from {{ ref('stg_guests') }}

),

stg_rooms as (

    select room_id, room_type, base_price from {{ ref('stg_rooms') }}

)

select
    r.reservation_id,
    r.guest_id,
    r.room_id,
    r.hotel_id,
    rm.room_type,
    r.check_in_date,
    r.check_out_date,
    r.nights,
    r.adults,
    r.children,
    r.rate_per_night,
    -- Додана метрика: сума бронювання
    round(r.nights * r.rate_per_night, 2) as total_amount,
    r.status,
    r.created_at
from stg_reservations r
-- Data Integrity: беремо лише бронювання гостей, що існують у вимірі
join stg_guests g on r.guest_id = g.guest_id
left join stg_rooms rm on r.room_id = rm.room_id
