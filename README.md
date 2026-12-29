# Offline Edge Platform

**[Live demo](https://gerardrecinto.github.io/offline-edge-platform/)** (replays a recorded local run)

Field stations send telemetry to a server on a network with no internet. Nothing is lost when the server is down.

```sh
git clone https://github.com/gerardrecinto/offline-edge-platform && cd offline-edge-platform
make demo      # needs Docker and openssl, then open http://127.0.0.1:8097
```

The first run builds images and takes a few minutes. If it stops, run `docker compose logs --tail 30`.

![Dashboard](docs/screenshot.png)

```
C++ agent -> SQLite outbox -> gRPC (mutual TLS) -> Python ingest -> PostgreSQL
                                                      |
                                       Redis pub/sub -+      Flask API -> Vue dashboard
                                                             runbook search -> optional local model (Ollama)
```

## Proof

`make airgap` saves the images to one archive, deletes the built ones, loads the archive, starts on a network with no route out and checks:

- the containers cannot reach the internet
- an 8 second server outage leaves no gaps and no duplicates in the sequence numbers
- over-temperature readings raise alerts
- a station's certificate cannot report as another station
- the runbook assistant answers with no model

CI runs that, then the Ansible offline install in [deploy/ansible](deploy/ansible/site.yml).

## Limits

Synthetic civilian data. Docker only: Podman and RHEL hosts are untested. The model path is tested with a stub, not a running Ollama. Trade-offs and what is missing: [docs/DESIGN.md](docs/DESIGN.md).
