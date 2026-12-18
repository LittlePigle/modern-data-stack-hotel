{{ config(materialized='table') }}

with stg_guests as (

    select * from {{ ref('stg_guests') }}

)

select
    guest_id,
    full_name,
    email,
    phone,
    country,
    city,
    loyalty_tier,
    registration_date
from stg_guests
