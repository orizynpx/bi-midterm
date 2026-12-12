# Metabase's official image is Alpine (musl). The DuckDB driver ships a
# glibc-only native library and segfaults under musl/gcompat as soon as a
# connection is tested. Keep the pinned Metabase build, but run it on a
# Debian/Ubuntu JRE and install a pinned driver release.
FROM metabase/metabase:v0.64-lts AS metabase

FROM eclipse-temurin:25-jre-noble

ENV MB_PLUGINS_DIR=/plugins

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       ca-certificates \
       curl \
       fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /app /plugins \
    && curl -fsSL -o /plugins/duckdb.metabase-driver.jar \
       https://github.com/motherduckdb/metabase_duckdb_driver/releases/download/1.5.6.0/duckdb.metabase-driver.jar \
    && chmod 777 /plugins /plugins/duckdb.metabase-driver.jar

COPY --from=metabase /app/metabase.jar /app/metabase.jar
COPY --from=metabase /app/run_metabase.sh /app/run_metabase.sh
COPY --from=metabase /app/certs /app/certs

RUN chmod 755 /app/metabase.jar /app/run_metabase.sh

EXPOSE 3000

ENTRYPOINT ["/app/run_metabase.sh"]
