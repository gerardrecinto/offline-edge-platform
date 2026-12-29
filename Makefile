demo:            ## two stations, mutual TLS, dashboard on http://127.0.0.1:8097
	./certs.sh
	docker compose up -d --build --wait
	@echo "dashboard: http://127.0.0.1:8097   stop: make down"
down:
	docker compose down -v
test:
	python3 -m venv .venv && .venv/bin/pip -q install pytest==9.2.0 && .venv/bin/python -m pytest -q tests
	cd web && npm ci --silent && npm test --silent
airgap:          ## install from an image archive on a network with no way out
	./tests/airgap.sh
snapshot:
	.venv/bin/python -c "import json,time,urllib.request as u;g=lambda p:json.load(u.urlopen('http://127.0.0.1:8097/api/'+p));print(json.dumps({'taken':int(time.time()*1000),'devices':g('devices'),'alerts':g('alerts')[:8]}))" > web/public/snapshot.json
