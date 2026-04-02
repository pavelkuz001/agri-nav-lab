#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA_DIR="$ROOT_DIR/data/raw/euroc"
FILE_NAME="Machine_Hall_Datasets.zip"
URL="https://www.research-collection.ethz.ch/bitstreams/7b2419c1-62b5-4714-b7f8-485e5fe3e5fe/download"

mkdir -p "$DATA_DIR"
cd "$DATA_DIR"

curl --http1.1 -L -C - --retry 5 --retry-delay 5 -o "$FILE_NAME" "$URL"

if [ ! -f "$FILE_NAME" ]; then
    echo "Download failed"
    exit 1
fi

echo "Downloaded: $DATA_DIR/$FILE_NAME"
