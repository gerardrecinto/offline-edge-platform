# Design decisions

| Chose | Over | Why | Costs | Flip when |
|---|---|---|---|---|
| Outbox in SQLite on the station | In-memory queue | Readings survive an outage and a restart | Disk use grows while offline, no cap yet | Never for this case, add a cap |
| Delete only after ack, unique (device, seq) | Exactly-once transport | At-least-once plus a key is simple and testable | Resends cost bandwidth | Not needed |
| gRPC with mutual TLS | REST with shared token | Each station has its own identity, one schema for C++ and Python | Certificate issue and rotation, not automated here | A browser client has to send readings |
| Alerts written with the reading | Separate alert worker | No lost alerts if the worker is down | Rules run in the ingest path | Rules get slow |
| Redis pub/sub as a hint only | Redis streams or a broker | Losing a hint loses nothing | No replay | Other services must consume events |
| Runbook search first, model optional | Model only | Works with no model and cites its source | Keyword match, weak on rewording | A held-out test shows embeddings help |

Not built: certificate revocation, user login on the dashboard (it binds to 127.0.0.1), outbox size limit, Windows agent, real serial hardware.
