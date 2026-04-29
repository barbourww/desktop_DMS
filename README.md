# Raspberry Pi DMS API

FastAPI service to control a 64x32 RGB LED matrix (Adafruit bonnet + panel) with Sense HAT placeholders. Includes Swagger UI at `/docs`.

## Features
- GET/SET message text or formatted HTML
- GET current rendered image as RGB matrix
- Sense HAT placeholders: `{temp_c}`, `{temp_f}`, `{humidity_pct}`, `{pressure_hpa}`, `{pitch_deg}`, `{roll_deg}`, `{yaw_deg}`
- HTTP Basic Auth on every endpoint
- Auto-generated OpenAPI/Swagger docs

## Hardware assumptions
- Raspberry Pi with Adafruit RGB Matrix Bonnet
- 64x32 RGB LED matrix compatible with `rpi-rgb-led-matrix`
- Raspberry Pi Sense HAT attached (optional; placeholders return `N/A` if absent)

## Setup (Pi)
1. Enable interfaces
   - `sudo raspi-config` → Interface Options → enable SPI and I2C; reboot.
2. Install system deps
   ```bash
   sudo apt-get update
   sudo apt-get install -y libgraphicsmagick++-dev python3-dev python3-venv build-essential
   ```
3. Clone repo & create venv (Python 3.11+; tested with 3.12 via Pydantic v2)
   ```bash
   git clone <this repo>
   cd desktop_DMS
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   # On Raspberry Pi hardware (installs matrix driver from source):
   python3 -m pip install git+https://github.com/hzeller/rpi-rgb-led-matrix.git
   pip install -r requirements-hw.txt
   # On non-Pi dev machines (no hardware): skip the matrix driver:
   # pip install -r requirements.txt
   ```
4. Environment
   - Copy the sample and edit as needed:
   ```bash
   cp .env.example .env
   nano .env  # set DMS_BASIC_USER/DMS_BASIC_PASS and any overrides
   ```
5. Run the API
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   Swagger UI: `http://<pi-ip>:8000/docs` (Basic Auth prompts are per-request in the UI).

## systemd service (optional)
Create `/etc/systemd/system/dms.service`:
```ini
[Unit]
Description=Raspberry Pi DMS API
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi/desktop_DMS
EnvironmentFile=/home/pi/desktop_DMS/.env
ExecStart=/home/pi/desktop_DMS/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```
Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable dms
sudo systemctl start dms
```

## API overview
- `GET /message/text` → `{ "text": "..." }`
- `GET /message/format` → `{ "html": "..." }`
- `GET /image` → `{ "image": [[ [r,g,b], ...], ...] }`
- `GET /dms/metadata` → simple DMS metadata with IFC-style mapping fields
- `GET /dms/status` → simple DMS live status with IFC-style mapping fields
- `GET /dms/metadata/ifc` → stricter IFC-style DMS metadata exchange
- `GET /dms/status/ifc` → stricter IFC-style DMS status exchange
- `POST /message/text` → body `{ "text": "hello" }`
- `POST /message/text` → body `{ "text": "WALK", "layout": "large" }` for a single larger line
- `POST /message/format` → body `{ "html": "<span style='color:#ff0000'>Hi {temp_c}</span>", "layout": "compact" }`
- `POST /message/format` → body `{ "html": "<span style='color:#ffff00'><b>WALK</b></span>", "layout": "large" }` for a single larger line
- `GET /rrfb/status` → `{ "relayStatus": 0|1 }`
- `GET /rrfb/metadata` → simple RRFB metadata with IFC-style mapping fields
- `GET /rrfb/status/detail` → simple RRFB detailed status with IFC-style mapping fields
- `GET /rrfb/metadata/ifc` → stricter IFC-style RRFB metadata exchange
- `GET /rrfb/status/ifc` → stricter IFC-style RRFB status exchange
- `POST /rrfb/on|off|toggle` → `{ "relayStatus": 0|1 }`

Notes
- Allowed HTML tags: `<span style="color:#RRGGBB">`, `<b>`, `<strong>`, `<i>`, `<u>`, `<br>`
- Message layouts: `compact` wraps to multiple lines, `large` renders one centered larger line and truncates if needed.
- `DMS_LARGE_FONT_SIZE` controls the font size used by the `large` layout.
- If `large` looks the same size as `compact`, set `DMS_FONT_PATH` to a real `.ttf` font such as `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`.
- Simple metadata/status routes expose `ifc_mapping` fields for compatibility demos without pretending to be full IFC.
- `/ifc` routes use a stricter IFC-style exchange wrapper with schema, entity type, placement, and property sets.
- Sense HAT placeholders that fail to read return `N/A` gracefully.
- `rpi-rgb-led-matrix` wheels are not published for x86/macOS; install via `requirements-hw.txt` on the Pi, or omit on other platforms (the driver falls back to no-op).

## Development
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r dev-requirements.txt
cp .env.example .env  # adjust credentials if needed
pytest
```

## Files
- `app/main.py` – FastAPI app factory & wiring
- `app/routes.py` – HTTP endpoints + Basic Auth dependency
- `dms/config.py` – settings via env vars
- `dms/driver.py` – LED matrix hardware adapter (no-op if hardware missing)
- `dms/renderer.py` – HTML sanitization, text wrapping, PIL rendering
- `dms/placeholders.py` – Sense HAT data and substitution
- `dms/message_store.py` – in-memory state
- `dms/schemas.py` – Pydantic models
- `tests/` – pytest suite with hardware mocked
