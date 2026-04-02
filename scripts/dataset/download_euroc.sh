#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA_DIR="$ROOT_DIR/data/raw/euroc"
FILE_NAME="MH_01_easy.bag"
URL="http://robotics.ethz.ch/~asl-datasets/ijrr_euroc_mav_dataset/machine_hall/MH_01_easy/MH_01_easy.bag"

mkdir -p "$DATA_DIR"
cd "$DATA_DIR"

if [ -f "$FILE_NAME" ]; then
    echo "File already exists: $DATA_DIR/$FILE_NAME"
    exit 0
fi

curl -L "$URL" -o "$FILE_NAME"

if [ ! -f "$FILE_NAME" ]; then
    echo "Download failed"
    exit 1
fi

echo "Downloaded: $DATA_DIR/$FILE_NAME"
