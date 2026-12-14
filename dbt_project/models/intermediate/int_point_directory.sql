-- Shared directory that resolves a distribution point to its institution and
-- SPPG. Distribution points do not carry a service_unit_id in the OLTP schema;
-- the relationship is derived through route_stops -> routes.

with points as (

    select * from {{ ref('stg_sipgn_distribusi__distribution_points') }}

),

institutions as (

    select * from {{ ref('stg_sipgn_penerima_manfaat__recipient_institutions') }}

),

route_stops as (

    select * from {{ ref('stg_sipgn_distribusi__route_stops') }}

),

routes as (

    select * from {{ ref('stg_sipgn_distribusi__routes') }}

),

service_units as (

    select * from {{ ref('stg_sipgn_produksi__service_units') }}

),

resolved as (

    select
        p.distribution_point_id,
        p.point_code,
        p.location_name,
        p.location_type,
        p.address,
        p.latitude,
        p.longitude,
        p.receiving_open_time,
        p.receiving_close_time,
        p.pic_name,
        p.pic_contact,
        i.recipient_institution_id,
        i.institution_code,
        i.institution_name,
        i.institution_type,
        i.region_code,
        rs.route_id,
        rs.stop_sequence,
        r.service_unit_id,
        u.sppg_code,
        row_number() over (
            partition by p.distribution_point_id
            order by rs.stop_sequence, r.route_id, r.service_unit_id
        ) as route_rank
    from points as p
    left join institutions as i
        on p.distribution_point_id = i.distribution_point_id
    left join route_stops as rs
        on p.distribution_point_id = rs.distribution_point_id
    left join routes as r
        on rs.route_id = r.route_id
    left join service_units as u
        on r.service_unit_id = u.service_unit_id

)

select
    distribution_point_id,
    point_code,
    location_name,
    location_type,
    address,
    latitude,
    longitude,
    receiving_open_time,
    receiving_close_time,
    pic_name,
    pic_contact,
    recipient_institution_id,
    institution_code,
    institution_name,
    institution_type,
    region_code,
    route_id,
    service_unit_id,
    sppg_code
from resolved
where route_rank = 1
