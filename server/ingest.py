"""gRPC ingest with mutual TLS. A certificate may only report as its own device.

Alerts are written in the same step as the reading. Redis pub/sub only tells
dashboards that something changed, so losing a message loses nothing.
"""
import logging
import os
import pathlib
from concurrent import futures

import grpc
import redis

import edge_pb2
import edge_pb2_grpc
import store


class Ingest(edge_pb2_grpc.IngestServicer):
    def __init__(self):
        self.bus = redis.Redis.from_url(os.environ["REDIS_URL"], socket_timeout=1)

    def Send(self, batch, context):
        names = [n.decode() for n in context.auth_context().get("x509_common_name", [])]
        if batch.device_id not in names:
            context.abort(grpc.StatusCode.PERMISSION_DENIED, "certificate does not match device_id")
        if len(batch.readings) > 1000:
            context.abort(grpc.StatusCode.INVALID_ARGUMENT, "batch too large")
        readings = [{"seq": r.seq, "unix_ms": r.unix_ms, "temp_c": r.temp_c, "volts": r.volts}
                    for r in batch.readings]
        with store.connect() as db, db.transaction():
            new = store.save(db, batch.device_id, readings)
            for r in new:
                store.raise_alerts(db, batch.device_id, r)
        if new:
            try:
                self.bus.publish("readings", batch.device_id)
            except redis.RedisError:
                logging.warning("redis unavailable, dashboards will catch up by polling")
        return edge_pb2.Ack(last_seq=max((r["seq"] for r in readings), default=0))


def main():
    logging.basicConfig(level=logging.INFO)
    store.init()
    certs = pathlib.Path(os.environ.get("CERT_DIR", "/certs"))
    read = lambda n: (certs / n).read_bytes()
    creds = grpc.ssl_server_credentials([(read("server.key"), read("server.crt"))], read("ca.crt"), require_client_auth=True)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    edge_pb2_grpc.add_IngestServicer_to_server(Ingest(), server)
    server.add_secure_port("[::]:50051", creds)
    server.start()
    logging.info("ingest listening on 50051")
    server.wait_for_termination()


if __name__ == "__main__":
    main()
