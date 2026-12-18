with source as (

    select * from {{ source('raw_hotel', 'hotels') }}

),

renamed_and_cleaned as (

    select
        hotel_id,
        trim(hotel_name)                as hotel_name,
        trim(city)                      as city,
        star_rating,
        cast(opened_date as date)       as opened_date
    from source
    where hotel_id is not null

)

select * from renamed_and_cleaned
