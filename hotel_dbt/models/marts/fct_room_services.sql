{{ config(materialized='table') }}

with stg_services as (

    select * from {{ ref('stg_room_services') }}

),

fct_reservations as (

    select reservation_id, guest_id, hotel_id from {{ ref('fct_reservations') }}

)

select
    s.order_id,
    s.reservation_id,
    s.guest_id,
    r.hotel_id,
    s.room_id,
    s.service_name,
    s.quantity,
    s.unit_price,
    s.is_price_imputed,
    round(s.quantity * s.unit_price, 2) as revenue,
    s.ordered_at
from stg_services s
left join fct_reservations r on s.reservation_id = r.reservation_id
