#!/bin/bash
# Generate RS256 JWT signing keys for development
set -e
KEYS_DIR="$(dirname "$0")/dev-keys"
mkdir -p "$KEYS_DIR"
echo "Generating RS256 key pair..."
openssl genrsa -out "$KEYS_DIR/jwt_private.pem" 4096
openssl rsa -in "$KEYS_DIR/jwt_private.pem" -pubout -out "$KEYS_DIR/jwt_public.pem"
chmod 600 "$KEYS_DIR/jwt_private.pem"
echo "Keys generated in $KEYS_DIR"
echo "IMPORTANT: Never commit private keys to source control!"
