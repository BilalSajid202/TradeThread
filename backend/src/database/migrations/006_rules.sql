CREATE TABLE rule_editions(tenant TEXT,id TEXT,scope TEXT,creator TEXT,created TEXT,payload TEXT,PRIMARY KEY(tenant,id));
CREATE INDEX rules_by_scope ON rule_editions(tenant,scope,created);
