import os
import polars as pl
import adbc_driver_postgresql.dbapi as dbapi
from pipelines.sources.synthetic_sources import (
    generate_produksi_tables,
    generate_distribusi_tables,
    generate_penerima_manfaat_tables,
)

def _pg_uri(db_env: str, host_env: str, port_env: str) -> str:
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "password")
    db = os.getenv(db_env)
    host = os.getenv(host_env, "localhost")
    port = os.getenv(port_env, "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}"

def seed_database(tables: dict[str, pl.DataFrame], uri: str) -> None:
    with dbapi.connect(uri) as conn:
        with conn.cursor() as cur:
            for table_name in tables.keys():
                cur.execute(f'DROP TABLE IF EXISTS "{table_name}" CASCADE;')
            conn.commit()

    for table_name, df in tables.items():
        df.write_database(
            table_name=table_name,
            connection=uri,
            engine="adbc",
            if_table_exists="replace",
        )

def main() -> None:
    produksi_uri = _pg_uri("PG_DB_PRODUKSI", "PG_HOST_PRODUKSI", "PG_PORT_PRODUKSI")
    distribusi_uri = _pg_uri("PG_DB_DISTRIBUSI", "PG_HOST_DISTRIBUSI", "PG_PORT_DISTRIBUSI")
    penerima_uri = _pg_uri("PG_DB_PENERIMA_MANFAAT", "PG_HOST_PENERIMA_MANFAAT", "PG_PORT_PENERIMA_MANFAAT")

    seed_database(generate_produksi_tables(), produksi_uri)
    seed_database(generate_distribusi_tables(), distribusi_uri)
    seed_database(generate_penerima_manfaat_tables(), penerima_uri)

if __name__ == "__main__":
    main()