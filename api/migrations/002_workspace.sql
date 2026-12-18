CREATE TABLE parties(tenant TEXT REFERENCES tenants,id TEXT, name TEXT NOT NULL, creator TEXT, created TEXT, PRIMARY KEY(tenant,id));
CREATE TABLE orders(tenant TEXT,id TEXT, buyer TEXT, version INTEGER NOT NULL, creator TEXT, created TEXT, updated TEXT, PRIMARY KEY(tenant,id), FOREIGN KEY(tenant,buyer) REFERENCES parties);
CREATE TABLE revisions(tenant TEXT,id TEXT,version INTEGER, payload TEXT NOT NULL,creator TEXT,created TEXT,PRIMARY KEY(tenant,id,version), FOREIGN KEY(tenant,id) REFERENCES orders);
CREATE TABLE evidence(tenant TEXT,id TEXT,order_id TEXT, digest TEXT,channel TEXT,content TEXT,creator TEXT,created TEXT,PRIMARY KEY(tenant,id), FOREIGN KEY(tenant,order_id) REFERENCES orders);
CREATE TABLE audit(tenant TEXT,id TEXT,creator TEXT,created TEXT,action TEXT,resource TEXT,outcome TEXT,PRIMARY KEY(tenant,id));
CREATE TABLE outbox(tenant TEXT,id TEXT,order_id TEXT,version INTEGER,creator TEXT,created TEXT,PRIMARY KEY(tenant,id), UNIQUE(tenant,order_id,version));
CREATE TABLE retries(tenant TEXT,member TEXT,key_id TEXT,digest TEXT,result TEXT,PRIMARY KEY(tenant,member,key_id));
