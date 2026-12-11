-- ============================================================================
-- DATABASE: sipgn_distribusi
-- Note: service_unit_id and production_batch_code are logical FKs
--       referencing the sipgn_produksi database.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- MASTER TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE fleet_vehicles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.service_units
    license_plate VARCHAR(20) NOT NULL UNIQUE,
    vehicle_type VARCHAR(30) NOT NULL CHECK (vehicle_type IN ('box_truck', 'thermal_van', 'box_motorcycle')),
    container_capacity INTEGER NOT NULL CHECK (container_capacity > 0),
    has_temperature_control BOOLEAN NOT NULL DEFAULT FALSE,
    operational_status VARCHAR(30) NOT NULL DEFAULT 'ready' CHECK (operational_status IN ('ready', 'on_duty', 'maintenance', 'inactive')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE couriers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.service_units
    full_name VARCHAR(150) NOT NULL,
    phone_number VARCHAR(30) NOT NULL,
    driver_license_number VARCHAR(50) NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE distribution_points (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    point_code VARCHAR(32) NOT NULL UNIQUE,
    location_name VARCHAR(150) NOT NULL,
    location_type VARCHAR(30) NOT NULL CHECK (location_type IN ('paud', 'sd', 'smp', 'sma', 'posyandu')),
    address TEXT NOT NULL,
    latitude NUMERIC(9,6) NOT NULL,
    longitude NUMERIC(9,6) NOT NULL,
    receiving_open_time TIME NOT NULL,
    receiving_close_time TIME NOT NULL,
    pic_name VARCHAR(150) NOT NULL,
    pic_contact VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE routes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.service_units
    route_code VARCHAR(32) NOT NULL UNIQUE,
    route_name VARCHAR(150) NOT NULL,
    estimated_duration_minutes INTEGER NOT NULL CHECK (estimated_duration_minutes > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE route_stops (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    route_id UUID NOT NULL REFERENCES routes(id) ON DELETE CASCADE,
    distribution_point_id UUID NOT NULL REFERENCES distribution_points(id),
    stop_sequence INTEGER NOT NULL CHECK (stop_sequence > 0),
    estimated_distance_km NUMERIC(6,2) NOT NULL CHECK (estimated_distance_km >= 0),
    UNIQUE (route_id, stop_sequence),
    UNIQUE (route_id, distribution_point_id)
);

CREATE TABLE container_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.service_units
    container_code VARCHAR(64) NOT NULL UNIQUE,
    container_type VARCHAR(50) NOT NULL,
    portion_capacity INTEGER NOT NULL CHECK (portion_capacity > 0),
    condition VARCHAR(30) NOT NULL DEFAULT 'good' CHECK (condition IN ('good', 'needs_repair', 'damaged')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- TRANSACTIONAL TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE delivery_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_number VARCHAR(64) NOT NULL UNIQUE,
    service_unit_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.service_units
    route_id UUID NOT NULL REFERENCES routes(id),
    fleet_vehicle_id UUID NOT NULL REFERENCES fleet_vehicles(id),
    courier_id UUID NOT NULL REFERENCES couriers(id),
    delivery_date DATE NOT NULL,
    departed_at TIMESTAMPTZ,
    returned_at TIMESTAMPTZ,
    status VARCHAR(30) NOT NULL DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'loading', 'in_transit', 'completed', 'cancelled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE shipment_loads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_id UUID NOT NULL REFERENCES delivery_orders(id) ON DELETE CASCADE,
    distribution_point_id UUID NOT NULL REFERENCES distribution_points(id),
    container_asset_id UUID NOT NULL REFERENCES container_assets(id),
    production_batch_code VARCHAR(64) NOT NULL, -- Logical FK -> sipgn_produksi.production_realizations
    portion_count INTEGER NOT NULL CHECK (portion_count > 0),
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    temperature_at_loading_c NUMERIC(5,2) NOT NULL
);

CREATE TABLE tracking_logs (
    id BIGSERIAL PRIMARY KEY,
    delivery_order_id UUID NOT NULL REFERENCES delivery_orders(id) ON DELETE CASCADE,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    latitude NUMERIC(9,6) NOT NULL,
    longitude NUMERIC(9,6) NOT NULL,
    cargo_temperature_c NUMERIC(5,2),
    speed_kmh NUMERIC(5,2) CHECK (speed_kmh >= 0)
);

CREATE TABLE handovers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_id UUID NOT NULL REFERENCES delivery_orders(id),
    distribution_point_id UUID NOT NULL REFERENCES distribution_points(id),
    arrived_at TIMESTAMPTZ NOT NULL,
    handed_over_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    portions_received INTEGER NOT NULL CHECK (portions_received >= 0),
    temperature_at_receipt_c NUMERIC(5,2) NOT NULL,
    recipient_name VARCHAR(150) NOT NULL,
    photo_proof_url TEXT NOT NULL,
    signature_url TEXT NOT NULL,
    acceptance_status VARCHAR(30) NOT NULL CHECK (acceptance_status IN ('matched', 'short', 'rejected')),
    UNIQUE (delivery_order_id, distribution_point_id)
);

CREATE TABLE distribution_incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_id UUID NOT NULL REFERENCES delivery_orders(id),
    distribution_point_id UUID REFERENCES distribution_points(id),
    incident_type VARCHAR(30) NOT NULL CHECK (incident_type IN ('delay', 'food_spoilage', 'vehicle_issue', 'rejection')),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    affected_portions INTEGER NOT NULL DEFAULT 0 CHECK (affected_portions >= 0),
    description TEXT NOT NULL,
    photo_proof_url TEXT,
    resolution_status VARCHAR(30) NOT NULL DEFAULT 'open' CHECK (resolution_status IN ('open', 'in_progress', 'resolved'))
);

CREATE TABLE container_returns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    delivery_order_id UUID NOT NULL REFERENCES delivery_orders(id),
    distribution_point_id UUID NOT NULL REFERENCES distribution_points(id),
    picked_up_at TIMESTAMPTZ NOT NULL,
    arrived_at_kitchen_at TIMESTAMPTZ,
    containers_returned INTEGER NOT NULL CHECK (containers_returned >= 0),
    containers_discrepancy INTEGER NOT NULL DEFAULT 0,
    kitchen_staff_name VARCHAR(150),
    notes TEXT
);

CREATE TABLE container_return_details (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    container_return_id UUID NOT NULL REFERENCES container_returns(id) ON DELETE CASCADE,
    container_asset_id UUID NOT NULL REFERENCES container_assets(id),
    return_condition VARCHAR(20) NOT NULL CHECK (return_condition IN ('intact', 'damaged', 'missing')),
    UNIQUE (container_return_id, container_asset_id)
);

-- ----------------------------------------------------------------------------
-- INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_delivery_orders_sppg_date ON delivery_orders(service_unit_id, delivery_date);
CREATE INDEX idx_shipment_loads_batch ON shipment_loads(production_batch_code);
CREATE INDEX idx_tracking_logs_do_time ON tracking_logs(delivery_order_id, recorded_at DESC);
CREATE INDEX idx_handovers_point ON handovers(distribution_point_id, handed_over_at DESC);
