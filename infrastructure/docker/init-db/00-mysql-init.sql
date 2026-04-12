-- MySQL initialization for quant_platform
-- This script runs after the default database is created by MYSQL_DATABASE env var

-- Grant all privileges to quant user on quant_platform database
GRANT ALL PRIVILEGES ON quant_platform.* TO 'quant'@'%';

-- Required for certain operations like creating databases (schemas)
GRANT CREATE, ALTER, DROP, INDEX, CREATE VIEW, SHOW VIEW ON *.* TO 'quant'@'%';
FLUSH PRIVILEGES;
