#!/bin/sh
# Installs from an image archive onto a network with no way out, cuts the server
# off, and checks that no reading is lost or stored twice.
set -eu
cd "$(dirname "$0")/.."
./certs.sh
IMAGES="offline-edge/app:dev offline-edge/agent:dev postgres:17-alpine redis:8-alpine"
dc="docker compose -p edge-airgap -f compose.yaml -f compose.airgap.yaml"
trap 'rc=$?; [ $rc = 0 ] || $dc logs --tail 20; $dc down -v >/dev/null 2>&1; exit $rc' EXIT

docker compose build -q
for i in postgres:17-alpine redis:8-alpine; do docker pull -q $i >/dev/null; done
docker save $IMAGES -o bundle.tar
docker rmi offline-edge/app:dev offline-edge/agent:dev >/dev/null
docker load -q -i bundle.tar >/dev/null
$dc up -d --no-build --pull never --wait

if $dc exec -T api python -c "import socket;socket.create_connection(('1.1.1.1',443),3)" 2>/dev/null; then
  echo "FAIL: the network can reach the internet"; exit 1
fi
echo "ok  no route to the internet"

sql() { $dc exec -T db psql -U postgres -tAc "$1"; }
sleep 5
before=$(sql "select count(*) from readings where device_id='station-1'")
$dc stop server >/dev/null 2>&1
sleep 8
$dc start server >/dev/null 2>&1
sleep 25
read -r count max <<EOF
$(sql "select count(*) || ' ' || max(seq) from readings where device_id='station-1'")
EOF
[ "$count" -gt "$before" ] || { echo "FAIL: nothing arrived after the outage"; exit 1; }
[ "$count" -eq "$max" ] || { echo "FAIL: $count rows for $max sequence numbers"; exit 1; }
echo "ok  $count readings, no gaps and no duplicates after an 8s server outage"
[ "$(sql 'select count(*) from alerts')" -gt 0 ] || { echo "FAIL: no alerts"; exit 1; }
echo "ok  over-temperature alerts raised"

$dc exec -T server python - <<'PY'
import grpc, edge_pb2, edge_pb2_grpc
read = lambda n: open("/certs/" + n, "rb").read()
creds = grpc.ssl_channel_credentials(read("ca.crt"), read("station-2.key"), read("station-2.crt"))
stub = edge_pb2_grpc.IngestStub(grpc.secure_channel("server:50051", creds))
try:
    stub.Send(edge_pb2.Batch(device_id="station-1"), timeout=5)
    raise SystemExit("FAIL: station-2 reported as station-1")
except grpc.RpcError as e:
    assert e.code() == grpc.StatusCode.PERMISSION_DENIED, e
    print("ok  a station cannot report as another station")
PY
$dc exec -T api python - <<'PY'
import json, urllib.request
r = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8097/api/assist",
    json.dumps({"question": "station stopped reporting, what do I check?"}).encode(), {"Content-Type": "application/json"}))
out = json.load(r)
assert out["mode"] == "runbook" and "Station stopped reporting" in out["sources"][0], out
print("ok  runbook answer with no model and no network")
PY
