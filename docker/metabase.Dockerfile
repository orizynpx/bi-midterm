FROM metabase/metabase:v0.64-lts

USER root

RUN mkdir -p /plugins \
    && curl -L -o /plugins/duckdb.metabase-driver.jar \
       https://github.com/MotherDuck-Open-Source/metabase_duckdb_driver/releases/latest/download/duckdb.metabase-driver.jar \
    && chown -R metabase:metabase /plugins

USER metabase