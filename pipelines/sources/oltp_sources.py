import os
import dlt
from pathlib import Path
from pipelines.loaders.duckdb_loader import get_duckdb_path

def _pg_credentials(db: str, host_env: str, port_env: str) -> dict:
    return {
        "database": os.getenv(db),
        "username": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD", "password"),
        "host": os.getenv(host_env, "localhost"),
        "port": int(os.getenv(port_env, "5432")),
    }

def extract_load_oltp_domain(db_name: str, schema_name: str, host_env: str, port_env: str) -> dict[str, int]:
    creds = _pg_credentials(db_name, host_env, port_env)
    duck_path = get_duckdb_path()

    pipeline = dlt.pipeline(
        pipeline_name=f"extract_{schema_name}",
        destination=dlt.destinations.duckdb(str(duck_path)),
        dataset_name=schema_name,
    )

    source = dlt.sources.sql_database(creds, backend="psycopg2")
    load_info = pipeline.run(source)
    
    counts = {}
    for pkg in load_info.load_packages:
        for table_name in pkg.tables:
            counts[table_name] = len(pipeline.default_destination.sql_client().execute_sql(f"SELECT COUNT(*) FROM {schema_name}.{table_name}").fetchall())
    return counts

def extract_produksi_oltp() -> dict[str, int]:
    return extract_load_oltp_domain("PG_DB_PRODUKSI", "raw_sipgn_produksi", "PG_HOST_PRODUKSI", "PG_PORT_PRODUKSI")

def extract_distribusi_oltp() -> dict[str, int]:
    return extract_load_oltp_domain("PG_DB_DISTRIBUSI", "raw_sipgn_distribusi", "PG_HOST_DISTRIBUSI", "PG_PORT_DISTRIBUSI")

def extract_penerima_manfaat_oltp() -> dict[str, int]:
    return extract_load_oltp_domain("PG_DB_PENERIMA_MANFAAT", "raw_sipgn_penerima_manfaat", "PG_HOST_PENERIMA_MANFAAT", "PG_PORT_PENERIMA_MANFAAT")