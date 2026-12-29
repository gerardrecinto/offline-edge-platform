# Field station runbook

## Temperature alert
A temp_high alert means a station reported above 85 C. Check the fan and the vents, then confirm the next readings fall. Do not clear the alert without a reading below the limit.

## Low voltage alert
A volts_low alert means supply below 11.0 volts. Check the battery, the connector and the charger. Readings may stop if the supply keeps dropping.

## Station stopped reporting
If a station has no new readings, check the network link first. The agent keeps readings in its local outbox and sends them when the link returns, so do not delete the outbox file.

## Certificate rejected
If the server logs permission denied, the client certificate name does not match the device id. Issue a new certificate for that device id and restart the agent.
