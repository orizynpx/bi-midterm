-- ============================================================================
-- DATABASE: sipgn_distribusi
-- Catatan: satuan_pelayanan_id dan kode_batch_produksi adalah logical FK
--          yang merujuk ke database sipgn_produksi.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- MASTER TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE armada (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.satuan_pelayanan
    nomor_polisi VARCHAR(20) NOT NULL UNIQUE,
    jenis_kendaraan VARCHAR(30) NOT NULL CHECK (jenis_kendaraan IN ('mobil_box', 'van_termal', 'motor_box')),
    kapasitas_wadah INTEGER NOT NULL CHECK (kapasitas_wadah > 0),
    fasilitas_suhu BOOLEAN NOT NULL DEFAULT FALSE,
    status_operasional VARCHAR(30) NOT NULL DEFAULT 'siap' CHECK (status_operasional IN ('siap', 'bertugas', 'perawatan', 'nonaktif')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE kurir (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.satuan_pelayanan
    nama_lengkap VARCHAR(150) NOT NULL,
    nomor_telepon VARCHAR(30) NOT NULL,
    nomor_sim VARCHAR(50) NOT NULL UNIQUE,
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE titik_distribusi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kode_titik VARCHAR(32) NOT NULL UNIQUE,
    nama_lokasi VARCHAR(150) NOT NULL,
    jenis_lokasi VARCHAR(30) NOT NULL CHECK (jenis_lokasi IN ('paud', 'sd', 'smp', 'sma', 'posyandu')),
    alamat TEXT NOT NULL,
    koordinat_lat NUMERIC(9,6) NOT NULL,
    koordinat_lng NUMERIC(9,6) NOT NULL,
    jam_buka_terima TIME NOT NULL,
    jam_tutup_terima TIME NOT NULL,
    nama_pic VARCHAR(150) NOT NULL,
    kontak_pic VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE rute (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.satuan_pelayanan
    kode_rute VARCHAR(32) NOT NULL UNIQUE,
    nama_rute VARCHAR(150) NOT NULL,
    estimasi_durasi_menit INTEGER NOT NULL CHECK (estimasi_durasi_menit > 0),
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE titik_rute (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rute_id UUID NOT NULL REFERENCES rute(id) ON DELETE CASCADE,
    titik_distribusi_id UUID NOT NULL REFERENCES titik_distribusi(id),
    urutan_kunjungan INTEGER NOT NULL CHECK (urutan_kunjungan > 0),
    estimasi_jarak_km NUMERIC(6,2) NOT NULL CHECK (estimasi_jarak_km >= 0),
    UNIQUE (rute_id, urutan_kunjungan),
    UNIQUE (rute_id, titik_distribusi_id)
);

CREATE TABLE aset_wadah (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.satuan_pelayanan
    kode_wadah VARCHAR(64) NOT NULL UNIQUE,
    jenis_wadah VARCHAR(50) NOT NULL,
    kapasitas_porsi INTEGER NOT NULL CHECK (kapasitas_porsi > 0),
    kondisi VARCHAR(30) NOT NULL DEFAULT 'baik' CHECK (kondisi IN ('baik', 'perlu_perbaikan', 'rusak')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- TRANSACTIONAL TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE surat_jalan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nomor_surat_jalan VARCHAR(64) NOT NULL UNIQUE,
    satuan_pelayanan_id UUID NOT NULL, -- Logical FK -> sipgn_produksi.satuan_pelayanan
    rute_id UUID NOT NULL REFERENCES rute(id),
    armada_id UUID NOT NULL REFERENCES armada(id),
    kurir_id UUID NOT NULL REFERENCES kurir(id),
    tanggal_kirim DATE NOT NULL,
    waktu_berangkat TIMESTAMPTZ,
    waktu_kembali TIMESTAMPTZ,
    status VARCHAR(30) NOT NULL DEFAULT 'dijadwalkan' CHECK (status IN ('dijadwalkan', 'memuat', 'dalam_perjalanan', 'selesai', 'dibatalkan')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE muatan_pengiriman (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    surat_jalan_id UUID NOT NULL REFERENCES surat_jalan(id) ON DELETE CASCADE,
    titik_distribusi_id UUID NOT NULL REFERENCES titik_distribusi(id),
    aset_wadah_id UUID NOT NULL REFERENCES aset_wadah(id),
    kode_batch_produksi VARCHAR(64) NOT NULL, -- Logical FK -> sipgn_produksi.realisasi_produksi
    jumlah_porsi INTEGER NOT NULL CHECK (jumlah_porsi > 0),
    waktu_muat TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    suhu_saat_muat_c NUMERIC(5,2) NOT NULL
);

CREATE TABLE log_pelacakan (
    id BIGSERIAL PRIMARY KEY,
    surat_jalan_id UUID NOT NULL REFERENCES surat_jalan(id) ON DELETE CASCADE,
    waktu_catat TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    koordinat_lat NUMERIC(9,6) NOT NULL,
    koordinat_lng NUMERIC(9,6) NOT NULL,
    suhu_kargo_c NUMERIC(5,2),
    kecepatan_kmh NUMERIC(5,2) CHECK (kecepatan_kmh >= 0)
);

CREATE TABLE serah_terima (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    surat_jalan_id UUID NOT NULL REFERENCES surat_jalan(id),
    titik_distribusi_id UUID NOT NULL REFERENCES titik_distribusi(id),
    waktu_tiba TIMESTAMPTZ NOT NULL,
    waktu_serah_terima TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    jumlah_porsi_diterima INTEGER NOT NULL CHECK (jumlah_porsi_diterima >= 0),
    suhu_saat_terima_c NUMERIC(5,2) NOT NULL,
    nama_penerima VARCHAR(150) NOT NULL,
    bukti_foto_url TEXT NOT NULL,
    tanda_tangan_url TEXT NOT NULL,
    status_penerimaan VARCHAR(30) NOT NULL CHECK (status_penerimaan IN ('sesuai', 'kurang', 'ditolak')),
    UNIQUE (surat_jalan_id, titik_distribusi_id)
);

CREATE TABLE insiden_distribusi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    surat_jalan_id UUID NOT NULL REFERENCES surat_jalan(id),
    titik_distribusi_id UUID REFERENCES titik_distribusi(id),
    jenis_insiden VARCHAR(30) NOT NULL CHECK (jenis_insiden IN ('keterlambatan', 'kerusakan_makanan', 'kendala_armada', 'penolakan')),
    waktu_kejadian TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    jumlah_porsi_terdampak INTEGER NOT NULL DEFAULT 0 CHECK (jumlah_porsi_terdampak >= 0),
    deskripsi TEXT NOT NULL,
    bukti_foto_url TEXT,
    status_resolusi VARCHAR(30) NOT NULL DEFAULT 'terbuka' CHECK (status_resolusi IN ('terbuka', 'ditangani', 'selesai'))
);

CREATE TABLE pengembalian_wadah (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    surat_jalan_id UUID NOT NULL REFERENCES surat_jalan(id),
    titik_distribusi_id UUID NOT NULL REFERENCES titik_distribusi(id),
    waktu_jemput TIMESTAMPTZ NOT NULL,
    waktu_tiba_dapur TIMESTAMPTZ,
    jumlah_wadah_kembali INTEGER NOT NULL CHECK (jumlah_wadah_kembali >= 0),
    jumlah_wadah_selisih INTEGER NOT NULL DEFAULT 0,
    nama_petugas_dapur VARCHAR(150),
    catatan TEXT
);

CREATE TABLE detail_pengembalian_wadah (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pengembalian_wadah_id UUID NOT NULL REFERENCES pengembalian_wadah(id) ON DELETE CASCADE,
    aset_wadah_id UUID NOT NULL REFERENCES aset_wadah(id),
    kondisi_kembali VARCHAR(20) NOT NULL CHECK (kondisi_kembali IN ('lengkap', 'rusak', 'hilang')),
    UNIQUE (pengembalian_wadah_id, aset_wadah_id)
);

-- ----------------------------------------------------------------------------
-- INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_surat_jalan_sppg_tgl ON surat_jalan(satuan_pelayanan_id, tanggal_kirim);
CREATE INDEX idx_muatan_batch ON muatan_pengiriman(kode_batch_produksi);
CREATE INDEX idx_log_pelacakan_sj_waktu ON log_pelacakan(surat_jalan_id, waktu_catat DESC);
CREATE INDEX idx_serah_terima_titik ON serah_terima(titik_distribusi_id, waktu_serah_terima DESC);