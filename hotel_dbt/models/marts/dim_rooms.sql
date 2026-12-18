{{ config(materialized='table') }}

with stg_rooms as (

    select * from {{ ref('stg_rooms') }}

),

stg_hotels as (

    select hotel_id, hotel_name, city, star_rating from {{ ref('stg_hotels') }}

)

select
    r.room_id,
    r.hotel_id,
    h.hotel_name,
    h.city,
    h.star_rating,
    r.room_number,
    r.room_type,
    r.capacity,
    r.base_price,
    r.is_active
from stg_rooms r
left join stg_hotels h on r.hotel_id = h.hotel_id
