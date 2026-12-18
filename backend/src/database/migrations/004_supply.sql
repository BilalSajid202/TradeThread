CREATE TABLE pools(tenant TEXT,id TEXT,available INTEGER,expires TEXT,confirmed INTEGER,creator TEXT,created TEXT,version INTEGER,PRIMARY KEY(tenant,id));
CREATE TABLE stock_moves(tenant TEXT,id TEXT,pool TEXT,order_id TEXT,kind TEXT,quantity INTEGER,creator TEXT,created TEXT,PRIMARY KEY(tenant,id),FOREIGN KEY(tenant,pool) REFERENCES pools,FOREIGN KEY(tenant,order_id) REFERENCES orders);
CREATE TABLE check_costs(tenant TEXT,id TEXT,pool TEXT,unit_pkr TEXT,creator TEXT,created TEXT,PRIMARY KEY(tenant,id));
INSERT INTO grants_by_action VALUES ('supply','Procurement');
