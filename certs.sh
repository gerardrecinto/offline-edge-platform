#!/bin/sh
# Creates a throwaway CA, server and device certificates in ./certs. Never commit them.
set -eu
mkdir -p certs && cd certs
[ -f ca.crt ] && exit 0
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj /CN=edge-ca -keyout ca.key -out ca.crt 2>/dev/null
for name in server station-1 station-2; do
  openssl req -newkey rsa:2048 -nodes -subj "/CN=$name" -keyout $name.key -out $name.csr 2>/dev/null
  printf 'subjectAltName=DNS:%s,DNS:localhost\n' "$name" > ext
  openssl x509 -req -in $name.csr -CA ca.crt -CAkey ca.key -CAcreateserial -days 30 -extfile ext -out $name.crt 2>/dev/null
done
rm -f ext ./*.csr
chmod 644 ./*.key
