with source as (

    select * from {{ source('raw_hotel', 'guests') }}

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by guest_id
            order by registration_date desc nulls last
        ) as rn
    from source

),

renamed_and_cleaned as (

    select
        guest_id,
        trim(full_name)                                             as full_name,
        -- Обробка пустих email-ів: підставляємо технічну адресу
        coalesce(nullif(trim(lower(email)), ''), 'unknown@example.com') as email,
        trim(phone)                                                 as phone,
        trim(country)                                               as country,
        trim(city)                                                  as city,
        coalesce(loyalty_tier, 'None')                              as loyalty_tier,
        cast(registration_date as date)                             as registration_date
    from deduplicated
    where rn = 1

)

select * from renamed_and_cleaned
