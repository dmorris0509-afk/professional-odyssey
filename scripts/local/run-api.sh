#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
PO_AUTH_MODE=local_dev PO_ENABLE_DEV_IDENTITY=1 exec python3 -m app.local_api
