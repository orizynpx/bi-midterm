-- ============================================================================
-- DATABASE: sipgn_penerima_manfaat
-- Catatan: titik_distribusi_id dan serah_terima_distribusi_id adalah logical FK
--          ke sipgn_distribusi; kode_batch_produksi merujuk ke sipgn_produksi.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- MASTER TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE lembaga_penerima (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    titik_distribusi_id UUID NOT NULL UNIQUE, -- Logical FK -> sipgn_distribusi.titik_distribusi
    kode_lembaga VARCHAR(32) NOT NULL UNIQUE,
    nama_lembaga VARCHAR(150) NOT NULL,
    jenis_lembaga VARCHAR(30) NOT NULL CHECK (jenis_lembaga IN ('paud', 'sd', 'smp', 'sma', 'pesantren', 'posyandu')),
    alamat TEXT NOT NULL,
    kode_wilayah VARCHAR(20) NOT NULL,
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE kelompok_sasaran (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lembaga_penerima_id UUID NOT NULL REFERENCES lembaga_penerima(id),
    nama_kelompok VARCHAR(100) NOT NULL,
    tahun_ajaran_periode VARCHAR(30) NOT NULL,
    wali_kelompok VARCHAR(150),
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE penerima_manfaat (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lembaga_penerima_id UUID NOT NULL REFERENCES lembaga_penerima(id),
    kelompok_sasaran_id UUID NOT NULL REFERENCES kelompok_sasaran(id),
    nik_terenkripsi BYTEA NOT NULL, -- Simpan dalam bentuk ciphertext (AES-GCM / pgcrypto)
    nisn VARCHAR(20) UNIQUE,
    nama_lengkap VARCHAR(150) NOT NULL,
    tanggal_lahir DATE NOT NULL,
    jenis_kelamin CHAR(1) NOT NULL CHECK (jenis_kelamin IN ('L', 'P')),
    kategori_sasaran VARCHAR(30) NOT NULL CHECK (kategori_sasaran IN ('siswa', 'balita', 'ibu_hamil', 'ibu_menyusui')),
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE alergi_pantangan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerima_manfaat_id UUID NOT NULL REFERENCES penerima_manfaat(id) ON DELETE CASCADE,
    jenis_alergen VARCHAR(30) NOT NULL CHECK (jenis_alergen IN ('kacang', 'susu', 'telur', 'seafood', 'gluten', 'lainnya')),
    tingkat_keparahan VARCHAR(20) NOT NULL CHECK (tingkat_keparahan IN ('ringan', 'sedang', 'berat')),
    catatan_medis TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE petugas_lapangan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lembaga_penerima_id UUID NOT NULL REFERENCES lembaga_penerima(id),
    nama_lengkap VARCHAR(150) NOT NULL,
    peran VARCHAR(30) NOT NULL CHECK (peran IN ('guru', 'kader_posyandu', 'admin_lembaga')),
    kontak VARCHAR(50) NOT NULL,
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- TRANSACTIONAL TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE penerimaan_kiriman (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lembaga_penerima_id UUID NOT NULL REFERENCES lembaga_penerima(id),
    serah_terima_distribusi_id UUID NOT NULL UNIQUE, -- Logical FK -> sipgn_distribusi.serah_terima
    kode_batch_produksi VARCHAR(64) NOT NULL,        -- Logical FK -> sipgn_produksi.realisasi_produksi
    tanggal_terima DATE NOT NULL,
    waktu_terima TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    jumlah_porsi_diterima INTEGER NOT NULL CHECK (jumlah_porsi_diterima >= 0),
    diterima_oleh UUID NOT NULL REFERENCES petugas_lapangan(id),
    kondisi_fisik VARCHAR(30) NOT NULL CHECK (kondisi_fisik IN ('baik', 'rusak_sebagian', 'ditolak'))
);

CREATE TABLE penyaluran_harian (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerimaan_kiriman_id UUID NOT NULL REFERENCES penerimaan_kiriman(id) ON DELETE CASCADE,
    penerima_manfaat_id UUID NOT NULL REFERENCES penerima_manfaat(id),
    tanggal_salur DATE NOT NULL,
    status_penerimaan VARCHAR(30) NOT NULL CHECK (status_penerimaan IN ('diterima', 'tidak_hadir', 'ditolak_penerima')),
    porsi_khusus_alergi BOOLEAN NOT NULL DEFAULT FALSE,
    dicatat_oleh UUID NOT NULL REFERENCES petugas_lapangan(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (penerimaan_kiriman_id, penerima_manfaat_id)
);

CREATE TABLE umpan_balik_konsumsi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerimaan_kiriman_id UUID NOT NULL REFERENCES penerimaan_kiriman(id) ON DELETE CASCADE,
    kelompok_sasaran_id UUID NOT NULL REFERENCES kelompok_sasaran(id),
    persentase_habis_rata_rata NUMERIC(5,2) NOT NULL CHECK (persentase_habis_rata_rata BETWEEN 0 AND 100),
    penilaian_rasa SMALLINT NOT NULL CHECK (penilaian_rasa BETWEEN 1 AND 5),
    catatan_menu TEXT,
    dicatat_oleh UUID NOT NULL REFERENCES petugas_lapangan(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (penerimaan_kiriman_id, kelompok_sasaran_id)
);

CREATE TABLE pengukuran_antropometri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerima_manfaat_id UUID NOT NULL REFERENCES penerima_manfaat(id),
    tanggal_ukur DATE NOT NULL,
    berat_badan_kg NUMERIC(5,2) NOT NULL CHECK (berat_badan_kg > 0),
    tinggi_badan_cm NUMERIC(5,2) NOT NULL CHECK (tinggi_badan_cm > 0),
    lingkar_lengan_cm NUMERIC(4,1) CHECK (lingkar_lengan_cm > 0),
    status_gizi VARCHAR(30) NOT NULL CHECK (status_gizi IN ('gizi_buruk', 'gizi_kurang', 'gizi_baik', 'berisiko_lebih')),
    diukur_oleh UUID NOT NULL REFERENCES petugas_lapangan(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE laporan_kejadian_kesehatan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerimaan_kiriman_id UUID NOT NULL REFERENCES penerimaan_kiriman(id),
    penerima_manfaat_id UUID NOT NULL REFERENCES penerima_manfaat(id),
    kode_batch_produksi VARCHAR(64) NOT NULL, -- Logical FK -> sipgn_produksi.realisasi_produksi
    waktu_gejala TIMESTAMPTZ NOT NULL,
    jenis_gejala TEXT NOT NULL,
    tindakan_awal TEXT,
    status_penanganan VARCHAR(30) NOT NULL DEFAULT 'dilaporkan' CHECK (status_penanganan IN ('dilaporkan', 'investigasi', 'selesai')),
    dilaporkan_oleh UUID NOT NULL REFERENCES petugas_lapangan(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE riwayat_mutasi_penerima (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerima_manfaat_id UUID NOT NULL REFERENCES penerima_manfaat(id),
    kelompok_lama_id UUID REFERENCES kelompok_sasaran(id),
    kelompok_baru_id UUID REFERENCES kelompok_sasaran(id),
    kategori_lama VARCHAR(30) NOT NULL,
    kategori_baru VARCHAR(30) NOT NULL,
    tanggal_efektif DATE NOT NULL,
    alasan_mutasi TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_penerima_lembaga_aktif ON penerima_manfaat(lembaga_penerima_id, status_aktif);
CREATE INDEX idx_penerimaan_kiriman_batch ON penerimaan_kiriman(kode_batch_produksi);
CREATE INDEX idx_penyaluran_harian_tgl ON penyaluran_harian(tanggal_salur, penerima_manfaat_id);
CREATE INDEX idx_antropometri_penerima_tgl ON pengukuran_antropometri(penerima_manfaat_id, tanggal_ukur DESC);
CREATE INDEX idx_kejadian_kesehatan_batch ON laporan_kejadian_kesehatan(kode_batch_produksi, status_penanganan);