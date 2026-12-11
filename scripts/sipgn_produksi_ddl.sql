-- ============================================================================
-- DATABASE: sipgn_produksi
-- ============================================================================

-- ----------------------------------------------------------------------------
-- MASTER TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE satuan_pelayanan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kode_sppg VARCHAR(32) NOT NULL UNIQUE,
    nama_unit VARCHAR(150) NOT NULL,
    alamat TEXT NOT NULL,
    kode_wilayah VARCHAR(20) NOT NULL,
    kapasitas_porsi_harian INTEGER NOT NULL CHECK (kapasitas_porsi_harian > 0),
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE pengguna (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL REFERENCES satuan_pelayanan(id),
    nama_lengkap VARCHAR(150) NOT NULL,
    peran VARCHAR(30) NOT NULL CHECK (peran IN ('ahli_gizi', 'koki', 'gudang', 'admin')),
    email VARCHAR(150) NOT NULL UNIQUE,
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE pemasok (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nama_pemasok VARCHAR(150) NOT NULL,
    jenis_pemasok VARCHAR(30) NOT NULL CHECK (jenis_pemasok IN ('umkm', 'koperasi', 'distributor')),
    kontak VARCHAR(50) NOT NULL,
    alamat TEXT NOT NULL,
    status_verifikasi VARCHAR(30) NOT NULL DEFAULT 'menunggu' CHECK (status_verifikasi IN ('menunggu', 'terverifikasi', 'ditangguhkan')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE bahan_baku (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kode_bahan VARCHAR(32) NOT NULL UNIQUE,
    nama_bahan VARCHAR(150) NOT NULL,
    kategori VARCHAR(30) NOT NULL CHECK (kategori IN ('karbohidrat', 'protein', 'sayur', 'buah', 'bumbu')),
    satuan_dasar VARCHAR(20) NOT NULL,
    umur_simpan_hari INTEGER NOT NULL CHECK (umur_simpan_hari >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE menu (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kode_menu VARCHAR(32) NOT NULL UNIQUE,
    nama_menu VARCHAR(150) NOT NULL,
    kategori_sasaran VARCHAR(30) NOT NULL CHECK (kategori_sasaran IN ('paud', 'sd', 'smp', 'sma', 'ibu_hamil')),
    target_kalori NUMERIC(6,2) NOT NULL CHECK (target_kalori > 0),
    target_protein_gr NUMERIC(6,2) NOT NULL CHECK (target_protein_gr >= 0),
    status_aktif BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE komposisi_menu (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    menu_id UUID NOT NULL REFERENCES menu(id) ON DELETE CASCADE,
    bahan_baku_id UUID NOT NULL REFERENCES bahan_baku(id),
    takaran_per_porsi NUMERIC(10,3) NOT NULL CHECK (takaran_per_porsi > 0),
    satuan VARCHAR(20) NOT NULL,
    UNIQUE (menu_id, bahan_baku_id)
);

CREATE TABLE peralatan_dapur (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL REFERENCES satuan_pelayanan(id),
    nama_alat VARCHAR(150) NOT NULL,
    kapasitas VARCHAR(50),
    kondisi VARCHAR(30) NOT NULL DEFAULT 'baik' CHECK (kondisi IN ('baik', 'perlu_perawatan', 'rusak')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ----------------------------------------------------------------------------
-- TRANSACTIONAL TABLES
-- ----------------------------------------------------------------------------

CREATE TABLE rencana_produksi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL REFERENCES satuan_pelayanan(id),
    menu_id UUID NOT NULL REFERENCES menu(id),
    tanggal_produksi DATE NOT NULL,
    target_porsi INTEGER NOT NULL CHECK (target_porsi > 0),
    disetujui_oleh UUID REFERENCES pengguna(id),
    status VARCHAR(30) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'disetujui', 'selesai')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE penerimaan_bahan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL REFERENCES satuan_pelayanan(id),
    pemasok_id UUID NOT NULL REFERENCES pemasok(id),
    nomor_faktur VARCHAR(64) NOT NULL,
    tanggal_terima TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    diterima_oleh UUID NOT NULL REFERENCES pengguna(id),
    catatan_kondisi TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE detail_penerimaan_bahan (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    penerimaan_bahan_id UUID NOT NULL REFERENCES penerimaan_bahan(id) ON DELETE CASCADE,
    bahan_baku_id UUID NOT NULL REFERENCES bahan_baku(id),
    kode_batch_pemasok VARCHAR(64),
    jumlah_diterima NUMERIC(12,3) NOT NULL CHECK (jumlah_diterima > 0),
    tanggal_kedaluwarsa DATE,
    harga_satuan NUMERIC(14,2) NOT NULL CHECK (harga_satuan >= 0)
);

CREATE TABLE mutasi_stok (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL REFERENCES satuan_pelayanan(id),
    bahan_baku_id UUID NOT NULL REFERENCES bahan_baku(id),
    jenis_mutasi VARCHAR(30) NOT NULL CHECK (jenis_mutasi IN ('masuk', 'pakai_produksi', 'rusak', 'penyesuaian')),
    jumlah NUMERIC(12,3) NOT NULL,
    referensi_id UUID,
    waktu_mutasi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE realisasi_produksi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rencana_produksi_id UUID NOT NULL REFERENCES rencana_produksi(id),
    kode_batch_produksi VARCHAR(64) NOT NULL UNIQUE,
    waktu_mulai_masak TIMESTAMPTZ NOT NULL,
    waktu_selesai_masak TIMESTAMPTZ,
    jumlah_porsi_dihasilkan INTEGER NOT NULL DEFAULT 0 CHECK (jumlah_porsi_dihasilkan >= 0),
    penanggung_jawab_id UUID NOT NULL REFERENCES pengguna(id),
    status VARCHAR(30) NOT NULL DEFAULT 'proses' CHECK (status IN ('proses', 'siap_distribusi', 'ditolak')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE pemakaian_bahan_produksi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    realisasi_produksi_id UUID NOT NULL REFERENCES realisasi_produksi(id) ON DELETE CASCADE,
    bahan_baku_id UUID NOT NULL REFERENCES bahan_baku(id),
    detail_penerimaan_id UUID NOT NULL REFERENCES detail_penerimaan_bahan(id),
    jumlah_terpakai NUMERIC(12,3) NOT NULL CHECK (jumlah_terpakai > 0)
);

CREATE TABLE inspeksi_kualitas (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    realisasi_produksi_id UUID NOT NULL REFERENCES realisasi_produksi(id),
    diperiksa_oleh UUID NOT NULL REFERENCES pengguna(id),
    waktu_inspeksi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    suhu_makanan_c NUMERIC(5,2) NOT NULL,
    hasil_organoleptik VARCHAR(20) NOT NULL CHECK (hasil_organoleptik IN ('layak', 'tidak_layak')),
    sampel_disimpan BOOLEAN NOT NULL DEFAULT TRUE,
    catatan TEXT
);

CREATE TABLE pengemasan_batch (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    realisasi_produksi_id UUID NOT NULL REFERENCES realisasi_produksi(id),
    kode_wadah VARCHAR(64) NOT NULL,
    jumlah_porsi_per_wadah INTEGER NOT NULL CHECK (jumlah_porsi_per_wadah > 0),
    waktu_kemas TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status_serah_terima VARCHAR(30) NOT NULL DEFAULT 'menunggu_kurir' CHECK (status_serah_terima IN ('menunggu_kurir', 'diserahkan'))
);

CREATE TABLE limbah_produksi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    satuan_pelayanan_id UUID NOT NULL REFERENCES satuan_pelayanan(id),
    realisasi_produksi_id UUID REFERENCES realisasi_produksi(id),
    bahan_baku_id UUID REFERENCES bahan_baku(id),
    jumlah NUMERIC(12,3) NOT NULL CHECK (jumlah > 0),
    satuan VARCHAR(20) NOT NULL,
    alasan_buang TEXT NOT NULL,
    tanggal_catat TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (realisasi_produksi_id IS NOT NULL OR bahan_baku_id IS NOT NULL)
);

-- ----------------------------------------------------------------------------
-- INDEXES
-- ----------------------------------------------------------------------------
CREATE INDEX idx_rencana_produksi_sppg_tgl ON rencana_produksi(satuan_pelayanan_id, tanggal_produksi);
CREATE INDEX idx_mutasi_stok_sppg_bahan_waktu ON mutasi_stok(satuan_pelayanan_id, bahan_baku_id, waktu_mutasi DESC);
CREATE INDEX idx_detail_penerimaan_kedaluwarsa ON detail_penerimaan_bahan(bahan_baku_id, tanggal_kedaluwarsa);
CREATE INDEX idx_pemakaian_bahan_detail ON pemakaian_bahan_produksi(detail_penerimaan_id);
CREATE INDEX idx_pengemasan_batch_wadah ON pengemasan_batch(kode_wadah, status_serah_terima);