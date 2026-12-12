FROM metabase/metabase:v0.64-lts

USER root

RUN mkdir -p /plugins \
    && curl -L -o /plugins/duckdb.metabase-driver.jar \
       https://github.com/MotherDuck-Open-Source/metabase_duckdb_driver/releases/latest/download/duckdb.metabase-driver.jar \
    && chmod 777 /plugins/duckdb.metabase-driver.jar