CREATE TABLE tenants(id TEXT PRIMARY KEY);
CREATE TABLE staff(id TEXT PRIMARY KEY, tenant TEXT NOT NULL REFERENCES tenants, role TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, UNIQUE(tenant,id));
CREATE TABLE sessions(token TEXT PRIMARY KEY, member TEXT NOT NULL REFERENCES staff, expires BIGINT NOT NULL);
CREATE TABLE grants_by_action(action TEXT, role TEXT, PRIMARY KEY(action,role));
INSERT INTO grants_by_action VALUES ('edit','Sales'),('approve','Manager'),('audit','Auditor'),('invoice','Finance');
CREATE TABLE units(code TEXT PRIMARY KEY);
INSERT INTO units VALUES ('piece'),('kg'),('carton');
CREATE TABLE currencies(code TEXT PRIMARY KEY);
INSERT INTO currencies VALUES ('PKR'),('USD'),('AED');
