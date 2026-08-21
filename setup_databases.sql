-- Run this once, connected as postgres superuser:
--   psql -U postgres -f setup_databases.sql
--
-- Prati microservice ki separate database - idi "database-per-service" pattern,
-- real microservices architecture lo prathi service tana data ni exclusive ga own chestundi.

CREATE DATABASE auth_db;
CREATE DATABASE product_db;
CREATE DATABASE order_db;
CREATE DATABASE payment_db;
