-- ============================================================================
-- DATABASE: sipgn_penerima_manfaat
-- Note: distribution_point_id and distribution_handover_id are logical FKs
--       to sipgn_distribusi; production_batch_code references sipgn_produksi.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- MASTER TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE recipient_institutions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    distribution_point_id UUID NOT NULL UNIQUE, -- Logical FK -> sipgn_distribusi.distribution_points
    institution_code VARCHAR(32) NOT NULL UNIQUE,
    institution_name VARCHAR(150) NOT NULL,
    institution_type VARCHAR(30) NOT NULL CHECK (institution_type IN ('paud', 'sd', 'smp', 'sma', 'pesantren', 'posyandu')),
    address TEXT NOT NULL,
    region_code VARCHAR(20) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE target_groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recipient_institution_id UUID NOT NULL REFERENCES recipient_institutions(id),
    group_name VARCHAR(100) NOT NULL,
    academic_period VARCHAR(30) NOT NULL,
    group_supervisor VARCHAR(150),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE beneficiaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recipient_institution_id UUID NOT NULL REFERENCES recipient_institutions(id),
    target_group_id UUID NOT NULL REFERENCES target_groups(id),
    encrypted_nik BYTEA NOT NULL, -- Store as ciphertext (AES-GCM / pgcrypto)
    nisn VARCHAR(20) UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    date_of_birth DATE NOT NULL,
    gender CHAR(1) NOT NULL CHECK (gender IN ('M', 'F')),
    target_category VARCHAR(30) NOT NULL CHECK (target_category IN ('student', 'toddler', 'pregnant_women', 'lactating_women')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE allergies_restrictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    beneficiary_id UUID NOT NULL REFERENCES beneficiaries(id) ON DELETE CASCADE,
    allergen_type VARCHAR(30) NOT NULL CHECK (allergen_type IN ('peanut', 'dairy', 'egg', 'seafood', 'gluten', 'other')),
    severity_level VARCHAR(20) NOT NULL CHECK (severity_level IN ('mild', 'moderate', 'severe')),
    medical_notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE field_officers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recipient_institution_id UUID NOT NULL REFERENCES recipient_institutions(id),
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(30) NOT NULL CHECK (role IN ('teacher', 'posyandu_cadre', 'institution_admin')),
    contact VARCHAR(50) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- TRANSACTIONAL TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE shipment_receipts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recipient_institution_id UUID NOT NULL REFERENCES recipient_institutions(id),
    distribution_handover_id UUID NOT NULL UNIQUE, -- Logical FK -> sipgn_distribusi.handovers
    production_batch_code VARCHAR(64) NOT NULL,     -- Logical FK -> sipgn_produksi.production_realizations
    received_date DATE NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    portions_received INTEGER NOT NULL CHECK (portions_received >= 0),
    received_by UUID NOT NULL REFERENCES field_officers(id),
    physical_condition VARCHAR(30) NOT NULL CHECK (physical_condition IN ('good', 'partially_damaged', 'rejected'))
);

CREATE TABLE daily_distributions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shipment_receipt_id UUID NOT NULL REFERENCES shipment_receipts(id) ON DELETE CASCADE,
    beneficiary_id UUID NOT NULL REFERENCES beneficiaries(id),
    distribution_date DATE NOT NULL,
    receipt_status VARCHAR(30) NOT NULL CHECK (receipt_status IN ('received', 'absent', 'rejected_by_recipient')),
    is_allergy_special_portion BOOLEAN NOT NULL DEFAULT FALSE,
    recorded_by UUID NOT NULL REFERENCES field_officers(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (shipment_receipt_id, beneficiary_id)
);

CREATE TABLE consumption_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shipment_receipt_id UUID NOT NULL REFERENCES shipment_receipts(id) ON DELETE CASCADE,
    target_group_id UUID NOT NULL REFERENCES target_groups(id),
    average_completion_pct NUMERIC(5,2) NOT NULL CHECK (average_completion_pct BETWEEN 0 AND 100),
    taste_rating SMALLINT NOT NULL CHECK (taste_rating BETWEEN 1 AND 5),
    menu_notes TEXT,
    recorded_by UUID NOT NULL REFERENCES field_officers(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (shipment_receipt_id, target_group_id)
);

CREATE TABLE anthropometric_measurements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    beneficiary_id UUID NOT NULL REFERENCES beneficiaries(id),
    measurement_date DATE NOT NULL,
    weight_kg NUMERIC(5,2) NOT NULL CHECK (weight_kg > 0),
    height_cm NUMERIC(5,2) NOT NULL CHECK (height_cm > 0),
    arm_circumference_cm NUMERIC(4,1) CHECK (arm_circumference_cm > 0),
    nutritional_status VARCHAR(30) NOT NULL CHECK (nutritional_status IN ('severely_underweight', 'underweight', 'normal', 'overweight_risk')),
    measured_by UUID NOT NULL REFERENCES field_officers(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE health_incident_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shipment_receipt_id UUID NOT NULL REFERENCES shipment_receipts(id),
    beneficiary_id UUID NOT NULL REFERENCES beneficiaries(id),
    production_batch_code VARCHAR(64) NOT NULL, -- Logical FK -> sipgn_produksi.production_realizations
    symptom_onset_at TIMESTAMPTZ NOT NULL,
    symptom_type TEXT NOT NULL,
    initial_action TEXT,
    handling_status VARCHAR(30) NOT NULL DEFAULT 'reported' CHECK (handling_status IN ('reported', 'investigating', 'resolved')),
    reported_by UUID NOT NULL REFERENCES field_officers(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE beneficiary_mutation_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    beneficiary_id UUID NOT NULL REFERENCES beneficiaries(id),
    previous_group_id UUID REFERENCES target_groups(id),
    new_group_id UUID REFERENCES target_groups(id),
    previous_category VARCHAR(30) NOT NULL,
    new_category VARCHAR(30) NOT NULL,
    effective_date DATE NOT NULL,
    mutation_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_beneficiaries_institution_active ON beneficiaries(recipient_institution_id, is_active);
CREATE INDEX idx_shipment_receipts_batch ON shipment_receipts(production_batch_code);
CREATE INDEX idx_daily_distributions_date ON daily_distributions(distribution_date, beneficiary_id);
CREATE INDEX idx_anthropometric_beneficiary_date ON anthropometric_measurements(beneficiary_id, measurement_date DESC);
CREATE INDEX idx_health_incidents_batch ON health_incident_reports(production_batch_code, handling_status);
