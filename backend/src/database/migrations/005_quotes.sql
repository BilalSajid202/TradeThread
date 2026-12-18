CREATE TABLE calculations(tenant TEXT,id TEXT,order_id TEXT,creator TEXT,created TEXT,payload TEXT,PRIMARY KEY(tenant,id), FOREIGN KEY(tenant,order_id) REFERENCES orders);
CREATE TABLE artifacts(tenant TEXT,id TEXT,order_id TEXT,creator TEXT,created TEXT,kind TEXT,sha TEXT,content TEXT,PRIMARY KEY(tenant,id),FOREIGN KEY(tenant,order_id) REFERENCES orders);
INSERT INTO grants_by_action VALUES ('price','Finance'),('price','Manager'),('classify','Reviewer'),('prepare','Documentation');
