# Raspberry Pi Zero W Weather Dashboard

An operational e-paper weather and system monitoring dashboard built with a Raspberry Pi Zero W and a Waveshare 4.2-inch monochrome display.

The dashboard combines indoor environmental measurements from two sources with local Raspberry Pi system information. It refreshes automatically, monitors measurement freshness, maintains last-known-good measurement caches, and calculates atmospheric pressure trends.

The project also includes a multi-channel remote diagnostic infrastructure developed during an extensive investigation of intermittent Raspberry Pi Zero W kernel panics.

## Features

### Weather and system monitoring

- Temperature, relative humidity, and atmospheric pressure from a TFA Dostmann WeatherHub COSY BARO sensor.
- Living room temperature and humidity from a DHT22 sensor.
- Three-hour atmospheric pressure trend indicator.
- Raspberry Pi Zero W hostname, IP address, CPU temperature, and system load.
- Automatic e-paper refreshes with a five-minute delay between refresh cycles.
- COSY BARO measurement freshness monitoring with a 15-minute threshold.
- Last-known-good measurement fallback for both COSY BARO and DHT22, with a 24-hour cache expiry.
- Persistent atmospheric pressure history with automatic retention management.
- Error logging and a 120-second subprocess timeout for each display refresh.
- systemd-managed background operation.
- PNG preview mode for checking the display layout without updating the e-paper panel.

### Diagnostics and reliability

- Remote UDP application-stage diagnostics.
- Independent one-second UDP system heartbeat.
- Independent one-second GPIO UART heartbeat.
- Remote Linux kernel console capture using a Raspberry Pi Debug Probe.
- Rotating diagnostic logs on a separate Raspberry Pi 4.
- Lightweight local system health monitoring.
- Targeted HTTPS packet capture using tcpdump.
- Standalone HTTPS stress-testing utility.
- Preview-only execution for isolating physical display operations.
- Automated application tests.
- Detailed documentation of the kernel panic investigation and evaluated mitigation.

## Project architecture

The system uses a Raspberry Pi 4 for COSY BARO reception and diagnostic collection, a Raspberry Pi Zero W for the physical dashboard, and a separate HTTPS API for DHT22 measurements.

In the current deployment, the DHT22 HTTPS endpoint is hosted on the Raspberry Pi 4.

### Raspberry Pi 4 — Weather sensor receiver

- Receives 868 MHz transmissions through an RTL-SDR USB receiver.
- Decodes TFA Dostmann WeatherHub COSY BARO (35.1154.01) messages using a modified `tfrec` receiver.
- Collects the latest decoded measurements.
- Exposes temperature, humidity, pressure, and the reception timestamp through a local HTTP API.

### Raspberry Pi Zero W — E-paper dashboard

- Retrieves COSY BARO measurements from the Raspberry Pi 4 over the local network.
- Retrieves DHT22 measurements from a separate HTTPS API.
- Renders measurements and system information on the Waveshare 4.2-inch e-paper display.
- Checks COSY BARO measurement freshness using the source timestamp.
- Stores the last valid COSY BARO and DHT22 measurements for fallback use.
- Maintains atmospheric pressure measurement history.
- Calculates and displays atmospheric pressure trends.
- Runs continuously through a systemd-managed refresh loop.
- Transmits lightweight diagnostic information to the independent collector.

### Raspberry Pi 4 — Diagnostic collector

The Raspberry Pi 4 also operates as an independent diagnostic collector.

Its diagnostic responsibilities include:

- Receiving application-stage UDP events.
- Receiving system heartbeat measurements.
- Recording UART heartbeat messages.
- Capturing Linux kernel console output.
- Maintaining rotating diagnostic logs.
- Capturing targeted HTTPS network traffic.
- Preserving investigation archives.

The diagnostic collector remains operational independently of the monitored Zero W.

This allows evidence to be preserved even when the Zero W experiences a fatal kernel failure.

## Data flow

```mermaid
flowchart TD
    COSY["TFA COSY BARO<br/>868.250 MHz"]
    SDR["RTL-SDR receiver"]
    TFREC["Modified tfrec"]
    COLLECTOR["Measurement collector"]
    HTTP["Local HTTP API<br/>Port 8765"]
    DHT["DHT22 sensor"]
    HTTPS["HTTPS measurement API"]
    ZERO["Raspberry Pi Zero W"]
    SYSTEM["Local system information"]
    CACHE["Last-known-good caches"]
    PRESSURE["Pressure history"]
    RENDER["Python dashboard<br/>Pillow rendering"]
    EPD["Waveshare 4.2-inch e-paper"]

    COSY --> SDR
    SDR --> TFREC
    TFREC --> COLLECTOR
    COLLECTOR --> HTTP
    HTTP --> ZERO

    DHT --> HTTPS
    HTTPS --> ZERO

    SYSTEM --> ZERO
    ZERO <--> CACHE
    ZERO <--> PRESSURE
    ZERO --> RENDER
    RENDER --> EPD
```

The Zero W also reads local system information for the display node section.

## Diagnostic architecture

```mermaid
flowchart LR
    subgraph ZERO["Raspberry Pi Zero W"]
        DASH["Dashboard application"]
        LOOP["Refresh loop"]
        HEART["UDP system heartbeat"]
        UART["UART heartbeat"]
        KERNEL["Linux kernel console"]
        MONITOR["Local health monitor"]
        CSV["Local CSV log"]

        LOOP --> DASH
        MONITOR --> CSV
    end

    subgraph PI4["Raspberry Pi 4"]
        UDP_RX["UDP event receiver"]
        HEART_RX["UDP heartbeat receiver"]
        UART_RX["UART receiver"]
        TCPDUMP["Targeted tcpdump capture"]
        LOGS["Rotating diagnostic logs"]
        PCAP["Rotating PCAP files"]
        ARCHIVE["Investigation archives"]

        UDP_RX --> LOGS
        HEART_RX --> LOGS
        UART_RX --> LOGS
        TCPDUMP --> PCAP
        LOGS --> ARCHIVE
        PCAP --> ARCHIVE
    end

    PROBE["Raspberry Pi Debug Probe"]

    DASH -->|"UDP 5140"| UDP_RX
    LOOP -->|"UDP 5140"| UDP_RX
    HEART -->|"UDP 5141"| HEART_RX

    UART --> PROBE
    KERNEL --> PROBE
    PROBE -->|"USB serial"| UART_RX

    DASH -.->|"HTTPS traffic"| TCPDUMP
```

The UDP and UART diagnostic channels provide complementary observations.

The UART connection does not depend on the Zero W's wireless network connection, making it particularly valuable when investigating wireless subsystem failures and kernel panics.

See [Diagnostic architecture](docs/debugging/diagnostic-architecture.md) for implementation details.

## Hardware

### Weather dashboard

| Component | Purpose |
|---|---|
| Raspberry Pi Zero W | Dashboard processing and display control |
| Waveshare 4.2-inch monochrome e-paper display, Rev 2.1 | 400 × 300 pixel dashboard |
| Raspberry Pi 4 | Sensor reception, API hosting, and diagnostic collection |
| RTL-SDR USB receiver | WeatherHub radio reception |
| TFA Dostmann WeatherHub COSY BARO 35.1154.01 | Temperature, humidity, and atmospheric pressure |
| DHT22 sensor | Additional indoor temperature and humidity measurements |

### Diagnostic hardware

| Component | Purpose |
|---|---|
| Raspberry Pi Debug Probe | Independent GPIO UART console capture |
| GPIO UART connection | Kernel console and user-space heartbeat transmission |
| USB connection to Raspberry Pi 4 | Independent serial data collection |

The original Raspberry Pi Zero W remains the active dashboard platform.

A Raspberry Pi Zero 2 W is available as an alternative platform but was not used in the completed comparative stability tests.

The original Zero W currently operates without a heatsink or active cooling.

Additional cooling will be evaluated after the final enclosure has been tested.

See [Hardware setup](docs/debugging/hardware-setup.md) for the diagnostic wiring, serial configuration, and hardware-related investigation details.

## Software structure

```text
raspberry-pi-zero-weather-dashboard/
├── .gitignore
├── README.md
├── config.example.json
├── config.local.json                  # Local only, ignored by Git
├── diagnostics/
│   ├── rpi4/
│   │   ├── heartbeat_receiver.py
│   │   ├── uart_receiver.py
│   │   └── udp_receiver.py
│   └── zero/
│       ├── dht22_stress_test.py
│       ├── heartbeat.py
│       ├── monitor.py
│       └── uart_heartbeat.py
├── docs/
│   └── debugging/
│       ├── README.md
│       ├── investigation-timeline.md
│       ├── diagnostic-architecture.md
│       ├── hardware-setup.md
│       ├── baseline-test.md
│       ├── https-stress-test.md
│       ├── kernel-panic-analysis.md
│       ├── packet-capture-analysis.md
│       └── resolution.md
├── src/
│   ├── dashboard_config.py
│   ├── dashboard_loop.py
│   ├── epaper_dashboard.py
│   ├── pressure_history.py
│   ├── udp_diagnostics.py
│   └── weather_dashboard.py
└── tests/
    ├── test_dashboard.py
    └── test_pressure_history.py
```

Runtime-generated measurement caches, pressure history, preview images, diagnostic logs, and packet captures are not part of the maintained source tree.

### `src/dashboard_config.py`

Loads the deployment-specific dashboard configuration.

The configuration separates local API addresses, measurement cache paths, and Waveshare driver paths from the application source.

### `src/epaper_dashboard.py`

The main dashboard application.

It retrieves sensor data, validates measurements, determines sensor status, maintains measurement caches and pressure history, renders the dashboard using Pillow, and sends the resulting image to the Waveshare display.

It also supports a preview mode:

```bash
python3 src/epaper_dashboard.py --preview
```

Preview mode saves `weather_dashboard_preview.png` in the current working directory without initializing or updating the e-paper display.

Sensor API requests and normal measurement processing are still performed.

### `src/dashboard_loop.py`

Runs the dashboard repeatedly using a subprocess.

Each refresh subprocess has a configured timeout of 120 seconds.

The loop records successful refreshes, nonzero exit codes, timeouts, and process startup failures.

After each attempt, the loop sleeps for 300 seconds before starting another refresh.

The interval between refresh starts therefore includes the execution time of the preceding refresh operation.

The loop also supports continuous preview-only execution:

```bash
python3 src/dashboard_loop.py --preview
```

This mode is useful for testing network communication and rendering without performing physical display updates.

The production service should be stopped before manually running another continuous dashboard loop.

### `src/pressure_history.py`

Maintains atmospheric pressure measurement history and calculates pressure trends.

The module handles:

- Measurement validation.
- Timezone-aware timestamps.
- Duplicate measurement timestamps.
- Automatic removal of outdated measurements.
- Persistent JSON history.
- Atomic replacement of the history file.
- Historical measurement selection.
- Pressure trend classification.
- Missing or invalid history.

### `src/udp_diagnostics.py`

Provides lightweight application-stage event transmission to the remote diagnostic collector.

Events include the process identifier, a monotonic timestamp, and the current application stage.

Diagnostic transmission is best-effort.

UDP transmission errors are handled so that an unavailable diagnostic collector does not normally prevent dashboard operation.

The diagnostic destination is currently defined in the source module and must be adapted to the local deployment where necessary.

### `src/weather_dashboard.py`

A lightweight command-line utility for testing the COSY BARO API independently of the e-paper display.

```bash
python3 src/weather_dashboard.py
```

It retrieves and prints the latest COSY BARO temperature, humidity, pressure, and reception timestamp.

## Sensor status indicators

### COSY BARO — Kitchen

The dashboard uses the `received_at` timestamp provided by the Raspberry Pi 4 API to determine measurement freshness.

| Status | Meaning |
|---|---|
| `ONLINE` | The API returns a valid measurement less than 15 minutes old. |
| `STALE` | A valid measurement is available but is at least 15 minutes old, or the API request failed and a valid cached measurement is available. |
| `OFFLINE` | No valid measurement is available from the API or local cache. |

The latest valid COSY BARO measurement is stored locally as a last-known-good cache.

Cached measurements must be less than 24 hours old, contain finite numeric temperature, humidity, and pressure values, have humidity between 0 and 100 percent, and include a timezone-aware timestamp.

The original sensor reception timestamp is preserved when caching measurements.

Cache age is calculated from this timestamp rather than from the time the cache file was written.

If the API becomes unavailable, the dashboard displays cached values with the `STALE` indicator.

If the cache is missing, invalid, or at least 24 hours old, the dashboard displays `OFFLINE` and unavailable values.

API measurements at least 24 hours old are also rejected, even if the API request itself succeeds.

The COSY BARO cache location is configured using `cosy_baro_cache_path` in `config.local.json`.

### DHT22 — Living room

The DHT22 section uses a separate HTTPS endpoint.

| Status | Meaning |
|---|---|
| `ONLINE` | The latest API request succeeded and returned valid measurements. |
| `STALE` | The request failed, but a previously saved valid measurement is available. |
| `OFFLINE` | The request failed and no valid saved measurement is available. |

The DHT22 status is based on request success and fallback availability.

Cached measurements must be less than 24 hours old, have valid numeric values, and contain a timezone-aware timestamp.

Older or invalid cached measurements are discarded.

The last successfully retrieved DHT22 values are stored locally at the path configured using `dht22_cache_path` in `config.local.json`.

An example cache location is:

```text
/home/pi/waveshare_epaper/dht22_last_good.json
```

The actual cache location is deployment-specific.

## Atmospheric pressure trend

The dashboard calculates the atmospheric pressure trend using historical COSY BARO measurements.

The trend is displayed next to the current atmospheric pressure value.

| Indicator | Meaning |
|---|---|
| ↗&#xFE0E; | Rising atmospheric pressure |
| →&#xFE0E; | Stable atmospheric pressure |
| ↘&#xFE0E; | Falling atmospheric pressure |

### Trend configuration

| Parameter | Value |
|---|---:|
| History retention | 24 hours |
| Comparison interval | 3 hours |
| Historical comparison tolerance | ±15 minutes |
| Trend threshold | 0.5 hPa |
| Maximum age of latest measurement for trend calculation | Less than 15 minutes |

The trend calculation compares the latest valid pressure measurement with the available historical measurement closest to three hours earlier.

The selected historical measurement must fall within the configured comparison tolerance.

The trend is classified as follows:

| Pressure change | Classification |
|---|---|
| Greater than +0.5 hPa | Rising |
| Between -0.5 and +0.5 hPa, inclusive | Stable |
| Less than -0.5 hPa | Falling |

The trend indicator is displayed only when the COSY BARO status is `ONLINE` and sufficient valid pressure history is available.

If suitable history is unavailable, the current pressure can still be displayed without a trend indicator.

### Pressure history storage

Pressure measurements are stored in:

```text
data/pressure_history.json
```

The history uses sensor measurement timestamps rather than dashboard refresh timestamps.

Repeated retrieval of the same sensor measurement does not create duplicate history entries.

Outdated and invalid measurements are excluded.

The history is retained across normal application restarts and system reboots.

The history file is updated using temporary-file creation followed by atomic replacement.

Atomic replacement reduces the risk of leaving a partially written history file, although it does not guarantee persistence through every possible storage or power failure.

### Initial history collection

A new installation does not immediately have sufficient pressure history for a three-hour comparison.

The trend indicator becomes available automatically after enough valid measurements have been collected.

No external weather forecast service is required.

The indicator describes the measured local atmospheric pressure trend.

It is not a complete weather prediction.

### Physical verification

The pressure trend feature was verified on the original Raspberry Pi Zero W on 2026-12-05.

The observed history contained:

| Metric | Recorded value |
|---|---:|
| Valid stored measurements | 43 |
| Available history duration | 4 h 12 min |
| Latest atmospheric pressure | 1027.1 hPa |
| Calculated trend | Falling |

The falling pressure trend indicator was visually confirmed on the physical e-paper display.

## HTTP APIs

### COSY BARO

The Raspberry Pi 4 exposes the latest measurement through a local HTTP endpoint.

Example endpoint:

```text
http://192.0.2.10:8765/api/cosy-baro
```

Example response:

```json
{
  "sensor": "TFA COSY BARO",
  "id": "example-sensor-id",
  "temperature_c": 23.9,
  "humidity_percent": 53,
  "pressure_hpa": 1020.6,
  "received_at": "2026-10-27T21:54:00+02:00"
}
```

The endpoint is intended for use on a trusted local network.

It does not currently provide authentication or TLS encryption.

The address `192.0.2.10` belongs to the TEST-NET-1 documentation range and is used here as a placeholder.

Replace it with the appropriate address for the actual deployment.

### DHT22

The dashboard retrieves DHT22 measurements from a separate HTTPS endpoint.

Example endpoint:

```text
https://sensor.example.com/api/lab_temp
```

The application expects an API response with a successful `status` value and numeric `temperature` and `humidity` fields.

The HTTPS request uses separate connection and read timeout values:

| Timeout | Value |
|---|---:|
| Connection timeout | 5 seconds |
| Read timeout | 12 seconds |

These values are not a guaranteed combined maximum duration for the complete HTTPS operation.

The dashboard refresh subprocess has an additional configured timeout of 120 seconds.

Ordinary API errors, connection failures, and invalid responses are handled through the measurement fallback mechanism.

The actual HTTPS endpoint must be configured locally.

## Local configuration

The dashboard reads deployment-specific settings from `config.local.json` in the repository root.

Copy `config.example.json` to `config.local.json`:

```bash
cp config.example.json config.local.json
```

Do not overwrite an existing working local configuration.

Configure the following values:

| Configuration key | Purpose |
|---|---|
| `cosy_baro_url` | COSY BARO receiver API endpoint |
| `cosy_baro_cache_path` | Local cache for the last valid COSY BARO measurement |
| `dht22_url` | DHT22 sensor API endpoint |
| `dht22_cache_path` | Local cache for the last valid DHT22 measurement |
| `waveshare_lib_path` | Waveshare Python driver library directory |

All five configuration values are required.

The local configuration file must be present on the Raspberry Pi Zero W before starting the dashboard service.

When upgrading from an earlier version, ensure that `cosy_baro_cache_path` has been added to the existing local configuration.

`config.local.json` is excluded from Git and must not be committed.

The diagnostic components currently contain additional deployment-specific settings, including collector addresses, source address filters, and serial device paths.

These settings must be reviewed separately when deploying the diagnostic infrastructure to another environment.

## Deployment and operation

### Operating environment

The current dashboard installation runs on:

| Component | Configuration |
|---|---|
| Device | Raspberry Pi Zero W |
| Operating system | Raspberry Pi OS Bullseye, 32-bit |
| Kernel | Linux 6.1.21+ #1642 |
| Architecture | ARMv6 |
| Application runtime | Python 3 |
| Display resolution | 400 × 300 pixels |
| Display interface | SPI and GPIO |

The dashboard uses:

- Pillow for image rendering.
- Requests for the DHT22 HTTPS API.
- The existing Waveshare Python driver for the physical display.
- Python standard library modules for configuration, measurement history, and diagnostic communication.

The diagnostic scripts primarily use Python standard library modules.

The standalone HTTPS stress-test utility additionally uses Requests.

The Waveshare driver is maintained separately from this repository.

An example driver library location is:

```text
/home/pi/waveshare_epaper/lib
```

The actual library location must match the local configuration.

### Application deployment

Clone the repository:

```bash
git clone https://github.com/i-xul/raspberry-pi-zero-weather-dashboard.git
cd raspberry-pi-zero-weather-dashboard
```

Before starting the application, ensure that:

- The required Python dependencies are available.
- The Waveshare driver is installed.
- SPI is enabled.
- The display is connected correctly.
- The local configuration file is present.
- The configured measurement APIs are accessible.
- The configured cache directories are writable by the application user.

The repository does not currently provide a fully automated installation procedure.

The existing operating system, driver, sensor API, and systemd configuration must be prepared separately.

### Preview verification

The display layout can be tested without initializing the physical e-paper panel:

```bash
python3 src/epaper_dashboard.py --preview
```

The generated preview image is:

```text
weather_dashboard_preview.png
```

Preview mode still performs sensor API requests and measurement processing.

It is not an offline rendering mode.

### Production service

The current installation uses the following systemd service:

```text
epaper-dashboard.service
```

The service runs the dashboard refresh loop in the background.

An illustrative service configuration is:

```ini
[Unit]
Description=Raspberry Pi Zero W COSY BARO Weather Dashboard
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/raspberry-pi-zero-weather-dashboard
Environment=PYTHONPATH=/home/pi/waveshare_epaper/lib
ExecStart=/usr/bin/python3 /home/pi/raspberry-pi-zero-weather-dashboard/src/dashboard_loop.py
Restart=on-failure
RestartSec=30

[Install]
WantedBy=multi-user.target
```

The username and paths are examples and must be adapted to the actual deployment.

After installing and validating the service configuration, reload systemd:

```bash
sudo systemctl daemon-reload
```

Start the dashboard:

```bash
sudo systemctl start epaper-dashboard.service
```

Enable automatic startup:

```bash
sudo systemctl enable epaper-dashboard.service
```

### Service inspection

Check the service status:

```bash
sudo systemctl status epaper-dashboard.service --no-pager
```

Check whether the service is running:

```bash
systemctl is-active epaper-dashboard.service
```

Check whether automatic startup is enabled:

```bash
systemctl is-enabled epaper-dashboard.service
```

View recent refresh logs:

```bash
sudo journalctl -u epaper-dashboard.service -n 30 --no-pager
```

Follow logs in real time:

```bash
sudo journalctl -u epaper-dashboard.service -f
```

The refresh loop records successful updates and failures.

A failed refresh does not terminate the loop under normal handled error conditions.

The systemd restart policy provides additional recovery from certain service-level failures.

Neither the subprocess timeout nor the systemd restart policy can independently recover a system that has entered a fatal kernel panic state.

The application has been tested recovering after power interruptions, although this does not guarantee recovery from every possible power or storage failure.

## Remote diagnostic infrastructure

The diagnostic infrastructure was developed to investigate intermittent complete system freezes on the original Raspberry Pi Zero W.

The diagnostic components are maintained separately from the normal dashboard application.

Most high-frequency diagnostic data is transmitted to the Raspberry Pi 4 rather than continuously written to the Zero W's local microSD card.

### Zero W diagnostic components

| Component | Purpose |
|---|---|
| `diagnostics/zero/monitor.py` | Lightweight local system health monitoring |
| `diagnostics/zero/heartbeat.py` | Independent UDP system heartbeat |
| `diagnostics/zero/uart_heartbeat.py` | Independent UART heartbeat |
| `diagnostics/zero/dht22_stress_test.py` | Standalone HTTPS workload for stability testing |
| `src/udp_diagnostics.py` | Application-stage diagnostic events |

### Raspberry Pi 4 diagnostic components

| Component | Purpose |
|---|---|
| `diagnostics/rpi4/udp_receiver.py` | Receives and stores application-stage events |
| `diagnostics/rpi4/heartbeat_receiver.py` | Receives and stores system heartbeat records |
| `diagnostics/rpi4/uart_receiver.py` | Captures UART heartbeat and kernel console output |
| tcpdump | Captures targeted HTTPS network traffic |

### Diagnostic channels

| Channel | Transport | Purpose |
|---|---|---|
| Application-stage events | UDP port 5140 | Application execution progress |
| System heartbeat | UDP port 5141 | System health and execution continuity |
| UART heartbeat | GPIO UART, 115200 baud | Network-independent user-space execution monitoring |
| Kernel console | GPIO UART, 115200 baud | Independent kernel-level failure evidence |
| HTTPS packet capture | Server-side Ethernet interface | TCP connection and encrypted network activity |
| Local system monitor | Local CSV file | Periodic system health measurements |

The UDP heartbeat and UART heartbeat normally operate at one-second intervals.

The local system health monitor records measurements at a 30-second interval.

The UART connection uses a Raspberry Pi Debug Probe connected to the Raspberry Pi 4 through USB.

### Diagnostic service configuration

The following services are used on the Zero W:

| Service | Purpose |
|---|---|
| `epaper-dashboard.service` | Production dashboard |
| `epaper-diagnostics.service` | Local system health monitor |
| `zero-heartbeat.service` | Remote UDP system heartbeat |
| `zero-uart-heartbeat.service` | Independent UART heartbeat |
| `epaper-preview-test.service` | Optional continuous preview test |
| `dht22-stress-test.service` | Optional isolated HTTPS stress test |

The following services are used on the Raspberry Pi 4:

| Service | Purpose |
|---|---|
| `zero-udp-diagnostics.service` | Application-stage event receiver |
| `zero-heartbeat-receiver.service` | System heartbeat receiver |
| `zero-uart-receiver.service` | UART diagnostic receiver |
| `zero-https-capture.service` | Targeted HTTPS packet capture |

The preview and stress-test services are intended for controlled diagnostic use rather than simultaneous normal production operation.

The systemd unit files are administered separately from the application repository.

Detailed service configuration examples are available in the debugging documentation.

### Diagnostic log retention

The remote collector uses bounded rotating log files.

| Diagnostic source | Configured rolling capacity |
|---|---:|
| Application-stage events | Approximately 30 MiB |
| UDP system heartbeat | Approximately 160 MiB |
| UART diagnostics | Approximately 160 MiB |
| HTTPS packet capture | Approximately 200 MB |

Actual storage usage depends on the generated traffic, rotation state, and archived investigation data.

Important evidence is copied into separate investigation archives before older rolling logs are overwritten.

### Lightweight operational inspection

On the Raspberry Pi Zero W:

```bash
uptime
free -m
vcgencmd measure_temp
vcgencmd measure_volts core
vcgencmd get_throttled
```

Check the active diagnostic services:

```bash
systemctl is-active \
    epaper-diagnostics.service \
    zero-heartbeat.service \
    zero-uart-heartbeat.service
```

On the Raspberry Pi 4, inspect recent application-stage events:

```bash
tail -n 25 ~/zero-diagnostics/zero-events.log
```

Inspect the latest system heartbeat:

```bash
tail -n 1 ~/zero-diagnostics/zero-heartbeat.log
```

Inspect recent UART output:

```bash
tail -n 10 ~/zero-diagnostics/zero-uart.log
```

More extensive diagnostic analysis is preferably performed on the Raspberry Pi 4 to avoid unnecessary load on the resource-constrained Zero W.

## Kernel panic investigation

The original Raspberry Pi Zero W experienced intermittent complete system freezes during dashboard operation.

The failures initially appeared as unexplained losses of network connectivity and system responsiveness.

The investigation progressively isolated the relevant workload and introduced independent diagnostic channels.

A fatal Linux kernel panic was eventually reproduced using a standalone HTTPS workload without dashboard rendering, physical display updates, or measurement cache operations.

### Captured kernel failure

The independent UART console captured the following failure signature:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

The captured failure occurred in the context of the Broadcom wireless driver's SDIO data-processing workqueue.

Targeted network packet capture showed that the final HTTPS connection completed TCP establishment and progressed into an exchange consistent with TLS negotiation.

The server subsequently transmitted data for which no further client acknowledgements were observed.

The independent UART output established that the reproduced failure was a genuine kernel panic rather than an ordinary network interruption.

The precise underlying cause of the invalid kernel memory access remains unresolved.

### Baseline stability test

Before the isolated HTTPS stress tests, the Zero W was monitored without the dashboard workload.

The independent UDP monitoring interval lasted approximately 47 hours and 14 minutes.

| Metric | Result |
|---|---:|
| Expected heartbeat records | 170,034 |
| Received heartbeat records | 170,028 |
| Missing heartbeat records | 6 |
| Heartbeat delivery rate | Approximately 99.9965% |
| Average recorded CPU utilization | 2.21% |
| Average recorded temperature | 37.78 °C |
| Maximum recorded temperature | 40.60 °C |
| Observed system failures | 0 |

This established a stable observation period without the application workload.

It did not independently establish that the hardware was free from intermittent faults.

### Evaluated mitigation

Following the captured kernel panic, relevant upstream Raspberry Pi issue reports were investigated.

A particularly relevant report was:

[Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)

The upstream discussion motivated an evaluation of a small SoC core voltage adjustment:

```ini
over_voltage=2
```

On the investigated device, the reported core voltage increased from 1.3500 V to 1.4000 V.

The CPU frequency configuration remained unchanged.

The original hardware, operating system, wireless firmware, power supply, and isolated HTTPS workload were retained.

The planned test duration and remote event-log capacity were increased separately to support the longer comparative observation period.

The voltage adjustment was evaluated as a device-specific mitigation rather than a general recommendation for Raspberry Pi devices.

### Comparative HTTPS stress-test results

| Metric | Test A — Original voltage | Test B — Adjusted voltage |
|---|---:|---:|
| Reported core voltage | 1.3500 V | 1.4000 V |
| Planned duration | 24 h | 72 h |
| Observed duration | 2 h 53 min | 41 h 25 min |
| Requests started | 333 | 4,771 |
| Completed requests | 332 | 4,770 |
| Successful requests | 332 | 4,767 |
| Handled request failures | 0 | 3 |
| Observed kernel panics | 1 | 0 |
| Termination | Fatal kernel panic | Manual stop |

Test B remained operational for approximately 14.36 times the observed duration of test A.

The three handled request failures during test B consisted of two HTTP 503 responses and one connection timeout.

The completed-request success rate was approximately 99.9371%.

The final request was interrupted by the intentional service stop and is excluded from the completed-request total.

The comparative test was manually stopped before its planned 72-hour duration.

The observed results support the voltage adjustment as a promising mitigation.

They do not establish a fourteenfold improvement in hardware reliability, prove permanent stability, or conclusively identify the underlying root cause.

### Thermal observations

| Metric | Baseline monitoring | Stress test B |
|---|---:|---:|
| Minimum temperature | 34.70 °C | 34.20 °C |
| Average temperature | 37.78 °C | 38.67 °C |
| Maximum temperature | 40.60 °C | 40.60 °C |

No recorded temperature reached 45 °C during test B.

The device operated without a heatsink or active cooling.

The observation periods differed in workload, voltage configuration, diagnostic activity, and potentially ambient temperature.

The temperature difference cannot therefore be attributed exclusively to the voltage adjustment.

No direct power consumption measurements or long-term electrical reliability measurements were performed.

### Investigation outcome

The original Raspberry Pi Zero W was returned to normal physical e-paper operation on 2026-12-05.

The first production refresh completed successfully.

Automatic production startup was restored, and the independent diagnostic infrastructure remained active.

The original dashboard development was subsequently resumed.

The voltage adjustment remains in use while long-term production stability continues to be evaluated.

The investigation is considered operationally successful, with a documented kernel-level failure and an experimentally supported mitigation.

The definitive underlying root cause remains unresolved.

### Detailed investigation documentation

The complete investigation is documented separately:

**[Investigating Raspberry Pi Zero W Kernel Panics Using Multi-Channel Remote Diagnostics](docs/debugging/README.md)**

| Document | Contents |
|---|---|
| [Investigation overview](docs/debugging/README.md) | Executive summary, key findings, and investigation scope |
| [Investigation timeline](docs/debugging/investigation-timeline.md) | Chronological progression from initial freezes to restored operation |
| [Diagnostic architecture](docs/debugging/diagnostic-architecture.md) | Multi-channel monitoring, diagnostic implementation, and evidence collection |
| [Hardware setup](docs/debugging/hardware-setup.md) | Original hardware, Debug Probe wiring, and serial console configuration |
| [Baseline stability test](docs/debugging/baseline-test.md) | Background monitoring and system health measurements |
| [HTTPS stress testing](docs/debugging/https-stress-test.md) | Isolated workload, comparative test design, and measured results |
| [Kernel panic analysis](docs/debugging/kernel-panic-analysis.md) | Captured kernel fault, wireless execution context, and upstream issue investigation |
| [Packet capture analysis](docs/debugging/packet-capture-analysis.md) | TCP connection behavior, apparent TLS failure phase, and retransmission analysis |
| [Resolution and mitigation](docs/debugging/resolution.md) | Voltage adjustment, rollback procedure, production restart, and remaining uncertainties |

The original diagnostic logs and packet captures are retained locally.

Only selected and reviewed diagnostic excerpts are included in the public documentation.

## Automated testing

The project includes automated tests for sensor data handling, dashboard behavior, measurement fallback, and atmospheric pressure trend calculation.

Run the complete test suite from the repository root:

```bash
python -m unittest discover -s tests -v
```

On systems where Python 3 is invoked explicitly:

```bash
python3 -m unittest discover -s tests -v
```

### Test coverage

| Test area | Number of tests |
|---|---:|
| COSY BARO measurement handling | 18 |
| DHT22 measurement handling | 10 |
| E-paper dashboard behavior | 5 |
| Atmospheric pressure history and trends | 11 |
| Total | 44 |

The complete test suite was executed successfully on the Windows development workstation on 2026-12-05.

```text
Ran 44 tests

OK
```

The tests cover behavior including:

- Valid sensor API responses.
- Invalid measurement values.
- Missing response fields.
- Measurement freshness.
- Cached measurement fallback.
- Cache expiration.
- Dashboard behavior when sensor data is unavailable.
- Pressure history validation.
- Duplicate pressure measurements.
- History retention.
- Rising, stable, and falling pressure trends.
- Missing or unsuitable historical comparison measurements.

Expected warning messages may appear during tests that simulate API failures or invalid measurements.

The final unittest result determines whether the test suite passed.

The automated tests validate application behavior under the covered conditions.

They do not replace physical display verification, operating system stability testing, or hardware reliability evaluation.

## Development and deployment workflow

Development is performed locally on Windows using VSCodium.

Changes are tested, committed, and pushed to GitHub before being retrieved on the Raspberry Pi devices.

```mermaid
flowchart LR
    WINDOWS["Windows development workstation"]
    VSCODIUM["VSCodium"]
    TESTS["Automated tests"]
    GIT["Local Git repository"]
    GITHUB["GitHub"]
    ZERO["Raspberry Pi Zero W"]
    PI4["Raspberry Pi 4"]

    WINDOWS --> VSCODIUM
    VSCODIUM --> TESTS
    TESTS --> GIT
    GIT --> GITHUB
    GITHUB -->|"Application deployment"| ZERO
    GITHUB -->|"Diagnostic deployment"| PI4
```

### Updating the dashboard application

On the Raspberry Pi Zero W:

```bash
cd ~/raspberry-pi-zero-weather-dashboard
git pull --ff-only
```

The refresh loop launches `epaper_dashboard.py` as a new Python process for each update.

Changes to the dashboard application and modules imported by the refresh subprocess are therefore normally picked up on the next cycle.

Changes to `dashboard_loop.py` itself require restarting the running loop to take effect:

```bash
sudo systemctl restart epaper-dashboard.service
```

Review configuration changes and dependency requirements before deploying updates.

### Updating diagnostic components

The Raspberry Pi 4 diagnostic receiver scripts are maintained in the Git repository.

The active receiver services use deployed copies in the local diagnostic directory.

Updating the Git checkout alone does not automatically replace those deployed copies.

Diagnostic updates must therefore include:

1. Retrieving the updated source.
2. Reviewing deployment-specific settings.
3. Validating the updated implementation.
4. Preserving existing diagnostic evidence where necessary.
5. Updating the deployed script.
6. Restarting the affected service.
7. Confirming continued diagnostic output.

The local Zero W system health monitor also has a known deployment-path difference.

Its maintained source is located at:

```text
diagnostics/zero/monitor.py
```

The existing service still uses the earlier local path:

```text
diagnostics/monitor.py
```

The earlier local file must not be removed until the service has been migrated and verified.

This deployment cleanup is deferred until it can be performed without unnecessarily interrupting active monitoring.

## COSY BARO receiver development

The TFA WeatherHub COSY BARO sensor was not supported by the original receiver configuration used for this project.

Initial attempts to decode its transmissions with `rtl_433` were unsuccessful.

The receiver implementation was therefore developed using the existing [baycom/tfrec](https://github.com/baycom/tfrec) project as its foundation.

The original `tfrec` software was developed by **Georg Acher and Deti Fliegl**.

Their work provides the RTL-SDR reception and WeatherHub protocol infrastructure on which the COSY BARO extension depends.

The project-specific extension adds support for WeatherHub message type `0x18`, including:

- CRC32 initialization value `0xCA0ABB08`.
- COSY BARO measurement decoding.
- JSON output.
- Duplicate-frame suppression.
- Python-based measurement collection.
- Local HTTP API access.

The modified receiver and its technical documentation are available here:

**[i-xul/tfrec — feature/cosy-baro](https://github.com/i-xul/tfrec/tree/feature/cosy-baro)**

The receiver remains a separate project and retains its original GPLv2 licensing and copyright notices.

## Security and deployment considerations

The dashboard and diagnostic infrastructure are intended for use within a controlled local network.

The COSY BARO HTTP API does not currently provide authentication or TLS encryption.

The UDP diagnostic channels do not provide cryptographic authentication or transport encryption.

They should not be exposed directly to untrusted networks.

The UART diagnostic connection provides access to system console output and may also provide interactive console access.

Physical access to the Debug Probe and its collector should therefore be controlled.

The diagnostic infrastructure may record deployment-specific information, including:

- Local network addresses.
- Device identifiers.
- Process identifiers.
- Kernel console messages.
- System activity patterns.
- Sensor measurements.
- Network connection metadata.
- TLS handshake information.

Raw diagnostic logs, local configuration files, and packet captures should not be committed to the public repository.

The debugging documentation uses reviewed excerpts and documentation-only addresses where appropriate.

The current diagnostic scripts require additional configuration review before deployment in a different network environment.

## Current project status

Status as of **2026-12-05**.

The original Raspberry Pi Zero W weather dashboard is operational.

### Implemented functionality

- [x] COSY BARO reception through RTL-SDR and modified tfrec.
- [x] COSY BARO measurement collection and local HTTP API.
- [x] DHT22 HTTPS measurement retrieval.
- [x] COSY BARO and DHT22 measurement display.
- [x] Raspberry Pi Zero W system information.
- [x] Automatic physical e-paper updates.
- [x] COSY BARO measurement freshness monitoring.
- [x] COSY BARO last-known-good fallback.
- [x] DHT22 last-known-good fallback.
- [x] Measurement cache expiration.
- [x] Refresh subprocess timeout and error logging.
- [x] systemd-managed background execution.
- [x] PNG preview generation.
- [x] Continuous preview-only execution.
- [x] Persistent atmospheric pressure history.
- [x] Three-hour atmospheric pressure trend calculation.
- [x] Physical pressure trend indicator verification.
- [x] Remote application-stage diagnostics.
- [x] Independent UDP system heartbeat.
- [x] Independent UART heartbeat.
- [x] Remote kernel console capture.
- [x] Targeted HTTPS packet capture.
- [x] Isolated HTTPS stress-testing utility.
- [x] Kernel panic reproduction and evidence preservation.
- [x] Comparative evaluation of the voltage mitigation.
- [x] Restoration of physical dashboard operation.
- [x] Automated application test suite with 44 passing tests.
- [x] Detailed kernel panic investigation documentation.

### Current production configuration

| Component | Status |
|---|---|
| Original Raspberry Pi Zero W | In use |
| Physical e-paper dashboard | Operational |
| Automatic dashboard startup | Enabled |
| Atmospheric pressure trend | Operational and visually verified |
| Local health monitoring | Active |
| Remote UDP diagnostics | Active |
| Independent UART diagnostics | Active |
| Targeted HTTPS packet capture | Active |
| Isolated HTTPS stress test | Inactive |
| Continuous preview test | Inactive |
| Evaluated core voltage mitigation | Retained |
| Long-term production stability evaluation | Ongoing |
| Definitive root-cause verification | Unresolved |

The service states describe the configuration verified during the return to normal production operation.

They are not live service status indicators.

## Future development

Potential future improvements include:

- Further refinement of the dashboard layout.
- Additional environmental measurement sources.
- Expanded configuration management.
- Additional automated tests.
- More comprehensive API failure recovery.
- Further deployment documentation.
- Improved diagnostic configuration portability.
- Migration of the local monitor service to the maintained source path.
- Review of diagnostic overhead and log retention.
- Evaluation of operating temperatures in the final enclosure.
- Long-term production stability monitoring.
- Evaluation of watchdog-based recovery where appropriate.
- Optional deeper analysis of archived HTTPS packet captures.
- Optional comparison with the available Raspberry Pi Zero 2 W.

The immediate objective is to continue normal dashboard operation and original application development while retaining sufficient diagnostic coverage to investigate any recurrence of the previously observed system failure.

## Planned RuuviTag integration

A RuuviTag Bluetooth Low Energy (BLE) environmental sensor is planned as an additional measurement source for the e-paper weather dashboard.

**Status: Planned — awaiting sensor acquisition.**

### Proposed architecture

The initial design is to receive RuuviTag BLE advertisements on the Raspberry Pi 4 and expose decoded measurements through a local API.

The Raspberry Pi Zero W would retrieve these measurements through the existing local network infrastructure.

This approach would avoid introducing continuous Bluetooth scanning on the resource-constrained dashboard device.

The final receiver architecture will be evaluated after the sensor has been acquired.

### Potential measurements

Depending on the selected RuuviTag model and supported data format:

- Temperature.
- Relative humidity.
- Atmospheric pressure.
- Battery voltage.
- Bluetooth signal strength (RSSI).
- Measurement timestamp and freshness.
- Acceleration data, if required by future applications.

The final dashboard layout and displayed measurements will be determined during implementation.

### Implementation roadmap

- [ ] Acquire a RuuviTag sensor.
- [ ] Identify the sensor model and supported BLE data format.
- [ ] Verify Bluetooth reception on the Raspberry Pi 4.
- [ ] Evaluate available RuuviTag decoding libraries.
- [ ] Implement measurement collection.
- [ ] Implement a local measurement API.
- [ ] Add RuuviTag configuration to the dashboard.
- [ ] Implement measurement validation.
- [ ] Implement measurement freshness monitoring.
- [ ] Implement last-known-good measurement fallback.
- [ ] Design an additional e-paper measurement section.
- [ ] Add automated tests.
- [ ] Verify physical display operation.
- [ ] Evaluate resource usage and long-term stability.
- [ ] Document the completed integration.

### Design objectives

- Preserve the existing COSY BARO and DHT22 functionality.
- Minimize additional resource consumption on the Raspberry Pi Zero W.
- Reuse the existing measurement validation and fallback architecture where appropriate.
- Maintain reliable operation without requiring an external cloud service.
- Keep deployment-specific settings separate from application source code.

Implementation will begin after the sensor has been acquired.

### References

- [Ruuvi](https://ruuvi.com/)
- [Ruuvi developer documentation](https://docs.ruuvi.com/)

## Credits

The COSY BARO receiver extension is based on [tfrec by Georg Acher and Deti Fliegl](https://github.com/baycom/tfrec).

The original authors retain credit for their software and protocol implementation.

This repository contains the separate Raspberry Pi Zero W dashboard application, not a replacement for the original receiver software.

The project also uses the existing Waveshare e-paper driver and the Raspberry Pi software and hardware ecosystem.

The Raspberry Pi Linux issue tracker and its contributors provided valuable technical context for the evaluated stability mitigation.

Relevant upstream references are included in the detailed debugging documentation.

## Related projects and resources

- [Modified tfrec COSY BARO receiver](https://github.com/i-xul/tfrec/tree/feature/cosy-baro)
- [Original tfrec project](https://github.com/baycom/tfrec)
- [Raspberry Pi documentation](https://www.raspberrypi.com/documentation/)
- [Raspberry Pi Debug Probe documentation](https://www.raspberrypi.com/documentation/microcontrollers/debug-probe.html)
- [Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)
- [Kernel panic investigation documentation](docs/debugging/README.md)
