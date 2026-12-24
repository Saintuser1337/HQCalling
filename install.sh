#!/bin/bash
# Installs the voice helper as a service that starts by itself. Run: sudo bash install.sh
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Run it with sudo"; exit 1; }
cd "$(dirname "$0")"
DIR=/opt/hq-calling
VOICE=https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/joe/medium/en_US-joe-medium.onnx

mkdir -p "$DIR"
cp hq_calling.py "$DIR/"
python3 -m venv "$DIR/venv" || { echo "Install python3-venv first (Debian/Ubuntu: apt install python3-venv)"; exit 1; }
"$DIR/venv/bin/pip" install "piper-tts>=1.9,<2"
for end in "" .json; do
	[ -s "$DIR/en_US-joe-medium.onnx$end" ] && continue
	"$DIR/venv/bin/python" -c 'import sys, urllib.request as u; u.urlretrieve(sys.argv[1], sys.argv[2])' "$VOICE$end" "$DIR/part"
	mv "$DIR/part" "$DIR/en_US-joe-medium.onnx$end"
done

cat > /etc/systemd/system/hq-calling.service <<UNIT
[Unit]
Description=HQ Calling voice helper
After=network.target

[Service]
WorkingDirectory=$DIR
ExecStart=$DIR/venv/bin/python $DIR/hq_calling.py --port 18765
DynamicUser=yes
ProtectHome=yes
MemoryMax=1G
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable hq-calling
systemctl restart hq-calling
sleep 5
"$DIR/venv/bin/python" -c 'import urllib.request as u; print("helper answers:", u.urlopen("http://127.0.0.1:18765/health", timeout=10).read().decode())'
