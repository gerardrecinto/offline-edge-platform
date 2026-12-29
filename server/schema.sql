CREATE TABLE IF NOT EXISTS readings (
  device_id text NOT NULL, seq bigint NOT NULL, at timestamptz NOT NULL,
  temp_c double precision NOT NULL, volts double precision NOT NULL,
  PRIMARY KEY (device_id, seq)
);
CREATE TABLE IF NOT EXISTS alerts (
  device_id text NOT NULL, seq bigint NOT NULL, rule text NOT NULL, value double precision NOT NULL,
  created timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (device_id, seq, rule)
);
