#!/bin/bash
# init-scripts/create-databases.sh
# Creates multiple databases in PostgreSQL

set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" <<-EOSQL
    CREATE DATABASE kazana_auth;
    CREATE DATABASE kazana_users;
    CREATE DATABASE kazana_projects;
    CREATE DATABASE kazana_payments;
EOSQL