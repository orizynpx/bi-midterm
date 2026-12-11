-- ============================================================================
-- DATABASE: sipgn_produksi
-- ============================================================================

-- ----------------------------------------------------------------------------
-- MASTER TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE service_units (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sppg_code VARCHAR(32) NOT NULL UNIQUE,
    unit_name VARCHAR(150) NOT NULL,
    address TEXT NOT NULL,
    region_code VARCHAR(20) NOT NULL,
    daily_portion_capacity INTEGER NOT NULL CHECK (daily_portion_capacity > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL REFERENCES service_units(id),
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(30) NOT NULL CHECK (role IN ('nutritionist', 'chef', 'warehouse', 'admin')),
    email VARCHAR(150) NOT NULL UNIQUE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE suppliers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_name VARCHAR(150) NOT NULL,
    supplier_type VARCHAR(30) NOT NULL CHECK (supplier_type IN ('msme', 'cooperative', 'distributor')),
    contact VARCHAR(50) NOT NULL,
    address TEXT NOT NULL,
    verification_status VARCHAR(30) NOT NULL DEFAULT 'pending' CHECK (verification_status IN ('pending', 'verified', 'suspended')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE raw_ingredients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingredient_code VARCHAR(32) NOT NULL UNIQUE,
    ingredient_name VARCHAR(150) NOT NULL,
    category VARCHAR(30) NOT NULL CHECK (category IN ('carbohydrate', 'protein', 'vegetable', 'fruit', 'seasoning')),
    base_unit VARCHAR(20) NOT NULL,
    shelf_life_days INTEGER NOT NULL CHECK (shelf_life_days >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE menus (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    menu_code VARCHAR(32) NOT NULL UNIQUE,
    menu_name VARCHAR(150) NOT NULL,
    target_category VARCHAR(30) NOT NULL CHECK (target_category IN ('paud', 'sd', 'smp', 'sma', 'pregnant_women')),
    target_calories NUMERIC(6,2) NOT NULL CHECK (target_calories > 0),
    target_protein_g NUMERIC(6,2) NOT NULL CHECK (target_protein_g >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE menu_compositions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    menu_id UUID NOT NULL REFERENCES menus(id) ON DELETE CASCADE,
    raw_ingredient_id UUID NOT NULL REFERENCES raw_ingredients(id),
    quantity_per_portion NUMERIC(10,3) NOT NULL CHECK (quantity_per_portion > 0),
    unit VARCHAR(20) NOT NULL,
    UNIQUE (menu_id, raw_ingredient_id)
);

CREATE TABLE kitchen_equipment (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL REFERENCES service_units(id),
    equipment_name VARCHAR(150) NOT NULL,
    capacity VARCHAR(50),
    condition VARCHAR(30) NOT NULL DEFAULT 'good' CHECK (condition IN ('good', 'needs_maintenance', 'damaged')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- TRANSACTIONAL TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE production_plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL REFERENCES service_units(id),
    menu_id UUID NOT NULL REFERENCES menus(id),
    production_date DATE NOT NULL,
    target_portions INTEGER NOT NULL CHECK (target_portions > 0),
    approved_by UUID REFERENCES users(id),
    status VARCHAR(30) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'approved', 'completed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ingredient_receipts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL REFERENCES service_units(id),
    supplier_id UUID NOT NULL REFERENCES suppliers(id),
    invoice_number VARCHAR(64) NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    received_by UUID NOT NULL REFERENCES users(id),
    condition_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ingredient_receipt_details (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingredient_receipt_id UUID NOT NULL REFERENCES ingredient_receipts(id) ON DELETE CASCADE,
    raw_ingredient_id UUID NOT NULL REFERENCES raw_ingredients(id),
    supplier_batch_code VARCHAR(64),
    quantity_received NUMERIC(12,3) NOT NULL CHECK (quantity_received > 0),
    expiry_date DATE,
    unit_price NUMERIC(14,2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE stock_mutations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL REFERENCES service_units(id),
    raw_ingredient_id UUID NOT NULL REFERENCES raw_ingredients(id),
    mutation_type VARCHAR(30) NOT NULL CHECK (mutation_type IN ('inbound', 'production_use', 'damaged', 'adjustment')),
    quantity NUMERIC(12,3) NOT NULL,
    reference_id UUID,
    mutated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE production_realizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    production_plan_id UUID NOT NULL REFERENCES production_plans(id),
    production_batch_code VARCHAR(64) NOT NULL UNIQUE,
    cooking_started_at TIMESTAMPTZ NOT NULL,
    cooking_finished_at TIMESTAMPTZ,
    portions_produced INTEGER NOT NULL DEFAULT 0 CHECK (portions_produced >= 0),
    person_in_charge_id UUID NOT NULL REFERENCES users(id),
    status VARCHAR(30) NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'ready_for_distribution', 'rejected')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE production_ingredient_usages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    production_realization_id UUID NOT NULL REFERENCES production_realizations(id) ON DELETE CASCADE,
    raw_ingredient_id UUID NOT NULL REFERENCES raw_ingredients(id),
    ingredient_receipt_detail_id UUID NOT NULL REFERENCES ingredient_receipt_details(id),
    quantity_used NUMERIC(12,3) NOT NULL CHECK (quantity_used > 0)
);

CREATE TABLE quality_inspections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    production_realization_id UUID NOT NULL REFERENCES production_realizations(id),
    inspected_by UUID NOT NULL REFERENCES users(id),
    inspected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    food_temperature_c NUMERIC(5,2) NOT NULL,
    organoleptic_result VARCHAR(20) NOT NULL CHECK (organoleptic_result IN ('pass', 'fail')),
    sample_retained BOOLEAN NOT NULL DEFAULT TRUE,
    notes TEXT
);

CREATE TABLE batch_packaging (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    production_realization_id UUID NOT NULL REFERENCES production_realizations(id),
    container_code VARCHAR(64) NOT NULL,
    portions_per_container INTEGER NOT NULL CHECK (portions_per_container > 0),
    packaged_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    handover_status VARCHAR(30) NOT NULL DEFAULT 'awaiting_courier' CHECK (handover_status IN ('awaiting_courier', 'handed_over'))
);

CREATE TABLE production_waste (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    service_unit_id UUID NOT NULL REFERENCES service_units(id),
    production_realization_id UUID REFERENCES production_realizations(id),
    raw_ingredient_id UUID REFERENCES raw_ingredients(id),
    quantity NUMERIC(12,3) NOT NULL CHECK (quantity > 0),
    unit VARCHAR(20) NOT NULL,
    disposal_reason TEXT NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (production_realization_id IS NOT NULL OR raw_ingredient_id IS NOT NULL)
);

-- ----------------------------------------------------------------------------
-- INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_production_plans_sppg_date ON production_plans(service_unit_id, production_date);
CREATE INDEX idx_stock_mutations_sppg_ingredient_time ON stock_mutations(service_unit_id, raw_ingredient_id, mutated_at DESC);
CREATE INDEX idx_ingredient_receipt_details_expiry ON ingredient_receipt_details(raw_ingredient_id, expiry_date);
CREATE INDEX idx_production_ingredient_usages_detail ON production_ingredient_usages(ingredient_receipt_detail_id);
CREATE INDEX idx_batch_packaging_container ON batch_packaging(container_code, handover_status);
