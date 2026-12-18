{{ config(materialized='table') }}

with stg_hotels as (

    select * from {{ ref('stg_hotels') }}

),

stg_rooms as (

    select
        hotel_id,
        count(*)              as rooms_count,
        avg(base_price)::numeric(10,2) as avg_room_price
    from {{ ref('stg_rooms') }}
    group by hotel_id

)

select
    h.hotel_id,
    h.hotel_name,
    h.city,
    h.star_rating,
    h.opened_date,
    coalesce(r.rooms_count, 0)      as rooms_count,
    coalesce(r.avg_room_price, 0)   as avg_room_price
from stg_hotels h
left join stg_rooms r on h.hotel_id = r.hotel_id
