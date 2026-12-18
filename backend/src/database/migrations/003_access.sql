CREATE TABLE invoices(tenant TEXT,id TEXT,order_id TEXT,creator TEXT,created TEXT,payload TEXT,PRIMARY KEY(tenant,id),FOREIGN KEY(tenant,order_id) REFERENCES orders);
