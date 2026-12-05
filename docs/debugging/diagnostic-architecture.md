# Diagnostic Architecture

[Back to investigation overview](README.md)

## Design objectives

The diagnostic infrastructure was developed to investigate intermittent complete system freezes affecting a Raspberry Pi Zero W.

Conventional application logs and remote SSH sessions were insufficient because the monitored device became completely inaccessible during failures.

The diagnostic architecture was therefore designed around the following principles:

- Preserve diagnostic evidence outside the monitored device.
- Minimize additional resource consumption on the Raspberry Pi Zero W.
- Avoid continuous high-frequency writes to its SD card.
- Monitor application execution and operating system health independently.
- Provide a diagnostic channel that does not depend on wireless networking.
- Capture kernel diagnostic output during fatal failures.
- Correlate application events with network traffic and system health.
- Limit diagnostic storage consumption through log rotation.
- Preserve important investigation periods in separate archives.
- Avoid automatic recovery mechanisms that could obscure the original failure.

The Raspberry Pi 4 serves as an independent diagnostic collector.

## Architecture overview

```mermaid
flowchart TD
    subgraph ZERO["Raspberry Pi Zero W"]
        APP["Dashboard / HTTPS stress test"]
        STAGE["Application-stage diagnostics"]
        UDP["Independent UDP heartbeat"]
        UART["Independent UART heartbeat"]
        KERNEL["Linux kernel console"]
        LOCAL["Local system health monitor"]
        CSV["Local rotating CSV log"]

        APP --> STAGE
        LOCAL --> CSV
    end

    subgraph NETWORK["Local network"]
        WIFI["Wi-Fi / Ethernet"]
    end

    PROBE["Raspberry Pi Debug Probe"]

    subgraph COLLECTOR["Raspberry Pi 4 diagnostic collector"]
        EVENTS["UDP event receiver :5140"]
        HEARTBEAT["UDP heartbeat receiver :5141"]
        SERIAL["UART receiver"]
        HTTPS["DHT22 HTTPS endpoint :443"]
        CAPTURE["Targeted tcpdump capture"]

        EVENTLOG["Rotating event logs"]
        HEARTLOG["Rotating heartbeat logs"]
        UARTLOG["Rotating UART logs"]
        PCAP["Rotating PCAP files"]
        ARCHIVE["Investigation archives"]

        EVENTS --> EVENTLOG
        HEARTBEAT --> HEARTLOG
        SERIAL --> UARTLOG
        CAPTURE --> PCAP

        EVENTLOG --> ARCHIVE
        HEARTLOG --> ARCHIVE
        UARTLOG --> ARCHIVE
        PCAP --> ARCHIVE
    end

    STAGE -->|"UDP 5140"| WIFI
    UDP -->|"UDP 5141"| WIFI
    WIFI --> EVENTS
    WIFI --> HEARTBEAT

    APP -->|"HTTPS requests"| WIFI
    WIFI --> HTTPS
    WIFI -.->|"Observed TCP traffic"| CAPTURE

    UART --> PROBE
    KERNEL --> PROBE
    PROBE -->|"USB serial"| SERIAL
```

The application-stage logger, UDP heartbeat, UART heartbeat, and packet capture provide complementary diagnostic information.

The UART connection remains independent of the Zero W's wireless network interface.

The Raspberry Pi 4 also hosts the DHT22 measurement endpoint in this deployment, allowing network traffic and server-side request logs to be correlated with client-side diagnostic events.

## Diagnostic channels

| Channel | Transport | Frequency | Primary purpose |
|---|---|---|---|
| Application-stage diagnostics | UDP port 5140 | Event-driven | Identify the last observed application operation |
| System heartbeat | UDP port 5141 | Approximately once per second | Monitor system health and network reachability |
| UART heartbeat | GPIO UART through Debug Probe | Approximately once per second | Monitor system activity independently of Wi-Fi |
| Kernel console | GPIO UART through Debug Probe | Event-driven | Capture kernel messages and fatal errors |
| HTTPS packet capture | Ethernet interface on Raspberry Pi 4 | Matching network traffic | Analyze TCP connection behavior |
| Local system health monitor | Local CSV file | Every 30 seconds | Preserve supplementary local measurements |

UDP port 5142 was reserved for possible future netconsole experiments but was not used during the completed investigation.

## Repository structure

The diagnostic source code is maintained in the dashboard repository.

```text
diagnostics/
├── rpi4/
│   ├── heartbeat_receiver.py
│   ├── uart_receiver.py
│   └── udp_receiver.py
└── zero/
    ├── dht22_stress_test.py
    ├── heartbeat.py
    ├── monitor.py
    └── uart_heartbeat.py

src/
├── dashboard_loop.py
├── epaper_dashboard.py
└── udp_diagnostics.py
```

The diagnostic scripts are intentionally separated from the main dashboard application.

Most diagnostic components use only the Python standard library.

The isolated HTTPS stress test additionally uses the Requests library.

## Application-stage diagnostics

### Purpose

Application-stage diagnostics identify which operation was being performed immediately before a failure.

Instead of relying exclusively on local application logs, the dashboard transmits short diagnostic messages to the Raspberry Pi 4.

### Implementation

The shared diagnostic helper is implemented in:

```text
src/udp_diagnostics.py
```

Its `send_stage()` function transmits a UDP datagram containing:

- Process identifier.
- Monotonic timestamp.
- Application-stage identifier.

An illustrative message is:

```text
pid=1234 monotonic=15000.123 stage=DHT22_HTTP_START
```

The destination is configured in the diagnostic helper.

The current implementation uses UDP port 5140.

Socket-related `OSError` exceptions are handled so that an unavailable diagnostic collector does not normally terminate the dashboard application.

UDP transmission is best-effort. Successful transmission does not guarantee delivery.

### Dashboard refresh stages

The dashboard refresh loop records events including:

```text
LOOP_START
LOOP_MODE_EPAPER
PROCESS_START
PROCESS_EXIT_OK
PROCESS_TIMEOUT
```

Additional events identify nonzero process exit codes and process startup failures.

The dashboard application records more detailed execution stages:

```text
DASHBOARD_START
COSY_BARO_FETCH_START
COSY_BARO_FETCH_DONE
DHT22_FETCH_START
DHT22_CACHE_READ_START
DHT22_CACHE_READ_DONE
DHT22_HTTP_START
DHT22_HTTP_DONE
DHT22_JSON_START
DHT22_JSON_DONE
DHT22_VALIDATION_START
DHT22_VALIDATION_DONE
DHT22_CACHE_WRITE_START
DHT22_CACHE_WRITE_DONE
DHT22_CACHE_REPLACE_START
DHT22_CACHE_REPLACE_DONE
DHT22_FETCH_SUCCESS
DHT22_FETCH_DONE
IMAGE_RENDERED
EPD_INIT_START
EPD_INIT_DONE
EPD_DISPLAY_START
EPD_DISPLAY_DONE
EPD_SLEEP_START
EPD_SLEEP_DONE
DASHBOARD_FINISHED
```

Additional diagnostic events cover request failures, cache failures, fallback behavior, and PNG preview generation.

A completed stage does not necessarily indicate that fresh sensor data was obtained.

For example, `COSY_BARO_FETCH_DONE` indicates that the retrieval function returned, while the returned data may originate from a fallback cache.

Similarly, `DHT22_HTTP_DONE` indicates that the HTTP request returned a response, not necessarily that the response contained valid measurements.

### Remote event receiver

The Raspberry Pi 4 runs:

```text
diagnostics/rpi4/udp_receiver.py
```

The deployed receiver listens on UDP port 5140.

Each received event is recorded with a collector-side timestamp and the source IP address.

Illustrative log entry:

```text
2026-12-03T02:01:48+02:00 | 192.0.2.20 | pid=1234 monotonic=15000.123 stage=DHT22_HTTP_START
```

The address and process identifier in this example are illustrative.

The receiver uses Python's `RotatingFileHandler`.

Its final investigation configuration retains:

- One active log file of up to approximately 10 MiB.
- Two rotated backup files.
- Approximately 30 MiB of total event-log capacity.

The original 1 MiB rotation threshold was increased before the extended comparative stress test.

## Independent UDP system heartbeat

### Purpose

The application-stage logger depends on the dashboard or stress-test process reaching an instrumented operation.

An independent heartbeat process was therefore introduced to monitor system activity even when the application was blocked or waiting for a network response.

### Implementation

The heartbeat sender is implemented in:

```text
diagnostics/zero/heartbeat.py
```

It runs as a separate Python process and transmits compact JSON messages to UDP port 5141 approximately once per second.

The sender does not continuously write heartbeat data to the local SD card.

System measurements are obtained from Linux procfs and sysfs interfaces.

### Collected measurements

| Field | Description |
|---|---|
| `type` | Message type identifier |
| `seq` | Heartbeat sequence number |
| `monotonic` | Sender monotonic timestamp |
| `uptime_s` | System uptime in seconds |
| `delay_ms` | Observed scheduling delay |
| `cpu_pct` | Calculated CPU busy percentage |
| `iowait_pct` | CPU I/O wait percentage |
| `irq_pct` | Hardware interrupt activity |
| `softirq_pct` | Software interrupt activity |
| `mem_available_kb` | Available system memory |
| `load_1m` | One-minute system load average |
| `procs_running` | Number of runnable processes |
| `procs_blocked` | Number of blocked processes |
| `temp_c` | Most recently sampled CPU temperature |
| `rx_bytes` | Wireless interface received bytes |
| `tx_bytes` | Wireless interface transmitted bytes |
| `rx_errors` | Receive errors |
| `rx_dropped` | Dropped receive packets |
| `tx_errors` | Transmit errors |
| `tx_dropped` | Dropped transmit packets |

CPU utilization is calculated from differences between consecutive `/proc/stat` samples.

The reported CPU busy percentage excludes idle time and I/O wait.

CPU temperature is sampled approximately every ten seconds and reused in intermediate heartbeat messages.

The sender uses monotonic scheduling to reduce cumulative timing drift.

### Remote heartbeat receiver

The Raspberry Pi 4 runs:

```text
diagnostics/rpi4/heartbeat_receiver.py
```

The receiver:

- Listens on UDP port 5141.
- Filters messages by the configured source IP address.
- Validates the expected heartbeat message type.
- Adds a collector-side reception timestamp.
- Stores each accepted heartbeat as a JSON log entry.
- Rotates the resulting log files.

The configured retention consists of one active 10 MiB log and 15 rotated backups.

The approximate total storage capacity is 160 MiB.

At the observed logging rate of approximately 36 MiB per day, this provides roughly four days of rolling heartbeat history.

Actual retention depends on message size and reception rate.

### Interpretation

Sequence numbers and monotonic timestamps make it possible to identify:

- Missing heartbeat messages.
- Unexpected process restarts.
- Extended transmission gaps.
- Scheduling irregularities.
- Resource exhaustion preceding a failure.

However, missing UDP heartbeats alone cannot distinguish between a network interruption, a blocked monitoring process, and a complete operating system failure.

The heartbeat sequence number also resets when the sender process restarts.

These limitations motivated the independent UART diagnostic channel.

## Independent UART heartbeat

### Purpose

The UART heartbeat provides evidence of system activity without depending on Wi-Fi, IP connectivity, DNS, or the HTTPS application.

This is particularly important when investigating possible wireless driver or networking-stack failures.

### Physical transport

The Zero W's GPIO UART interface is connected to a Raspberry Pi Debug Probe.

The Debug Probe is connected to the Raspberry Pi 4 through USB.

The serial interface operates at:

```text
115200 baud
8 data bits
No parity
1 stop bit
No hardware flow control
```

Detailed wiring and configuration are documented in [Hardware setup](hardware-setup.md).

### Heartbeat sender

The independent UART heartbeat is implemented in:

```text
diagnostics/zero/uart_heartbeat.py
```

The sender opens the existing Linux UART device and writes a short heartbeat message approximately once per second.

It does not continuously read system metrics or write local diagnostic files.

Each heartbeat contains:

- Linux boot identifier.
- Sender process identifier.
- Sequence number.
- Monotonic timestamp.
- Scheduling delay.

Illustrative message:

```text
UART_HEARTBEAT boot_id=<boot-id> pid=1234 seq=500 monotonic=15000.123 delay_ms=1.15
```

The boot identifier allows a system reboot to be distinguished from an ordinary heartbeat process restart.

The process runs as an unprivileged user with supplementary access to the `tty` group.

It does not require execution as root.

### Kernel console

The Linux kernel console uses the same UART interface.

Consequently, the serial stream contains both user-space heartbeat messages and kernel diagnostic output.

This allows kernel messages to be captured even when the Zero W's wireless network interface is no longer operational.

The heartbeat and kernel console share the serial transport, so their output may occasionally be interleaved.

## UART diagnostic receiver

The Raspberry Pi 4 runs:

```text
diagnostics/rpi4/uart_receiver.py
```

The receiver opens the Debug Probe's USB serial interface using a stable device path under:

```text
/dev/serial/by-id/
```

Using a persistent device identifier avoids depending exclusively on a potentially changing `/dev/ttyACM0` assignment.

The receiver implements:

- Nonblocking serial reads.
- Raw serial configuration.
- Exclusive serial device access.
- Line-oriented message processing.
- Collector-side timestamps with millisecond precision.
- Automatic reconnection after serial device errors.
- Bounded buffering of incomplete messages.
- Rotating log storage.

The receiver uses Python standard-library interfaces rather than requiring an additional serial communication package.

### Incomplete serial messages

Kernel failures may interrupt serial output before a complete newline-terminated message has been transmitted.

To reduce the risk of losing such evidence, the receiver implements an incomplete-line timeout.

If a partial message remains buffered without additional serial data for approximately two seconds, it is written to the log with the event type:

```text
UART_PARTIAL_TIMEOUT
```

The actual timeout may be slightly longer because of the receiver's polling interval.

A separate maximum line size limits unbounded buffer growth.

Messages exceeding the configured buffer threshold are recorded as partial messages.

This behavior was verified by transmitting a test message without a terminating newline.

### Log retention

The UART receiver retains:

- One active log file of approximately 10 MiB.
- Fifteen rotated backup files.
- Approximately 160 MiB of total serial-log capacity.

The receiver remains operational independently of the monitored Zero W.

This diagnostic channel captured the fatal kernel panic during HTTPS stress test A.

## Targeted HTTPS packet capture

### Purpose

Application-stage diagnostics identified HTTPS request execution as the final observed operation before multiple system freezes.

A server-side packet capture was introduced to determine how far the corresponding network connections progressed.

### Capture configuration

The Raspberry Pi 4 uses `tcpdump` to capture matching traffic on its Ethernet interface.

The capture is restricted to TCP port 443 traffic between the Zero W and the DHT22 HTTPS endpoint.

An illustrative command using documentation-only IP addresses is:

```bash
tcpdump -i eth0 -nn -p -s 0 -U \
    -C 10 -W 20 \
    -w zero-https.pcap \
    'host 192.0.2.20 and host 192.0.2.10 and tcp port 443'
```

The deployed systemd service additionally specifies a dedicated capture directory and an unprivileged user for post-initialization capture-file ownership.

Relevant capture options include:

| Option | Purpose |
|---|---|
| `-i eth0` | Capture on the selected Ethernet interface |
| `-nn` | Disable hostname and service-name resolution |
| `-p` | Avoid enabling promiscuous mode |
| `-s 0` | Capture complete packets up to the configured snapshot limit |
| `-U` | Flush captured packets to the output file promptly |
| `-C 10` | Rotate files at approximately 10 million bytes |
| `-W 20` | Retain a rotating set of up to 20 files |

The resulting capture ring has an approximate capacity of 200 MB.

The capture records TCP connection establishment, acknowledgements, encrypted payload lengths, retransmissions, and connection termination.

It does not decrypt HTTPS application data.

The capture also excludes DNS traffic because of its TCP port 443 filter.

### Limitations

The packet capture is performed on the server side rather than directly on the Zero W.

It cannot independently establish whether a transmitted packet reached the Zero W's wireless hardware or was processed by its networking stack.

The capture can nevertheless identify the last observed network exchange and correlate it with application-stage events and kernel output.

See [Packet capture analysis](packet-capture-analysis.md).

## Local system health monitor

The original lightweight local monitoring process remains available as an additional diagnostic channel.

Its source is maintained in:

```text
diagnostics/zero/monitor.py
```

The monitor records system health measurements to a rotating CSV file approximately every 30 seconds.

Recorded fields include:

- Timestamp.
- System uptime.
- One-minute and five-minute load averages.
- Available memory.
- Wireless receive errors and dropped packets.
- Wireless transmit errors and dropped packets.

The local monitor uses a rotation threshold of approximately 1 MiB.

Unlike the remote heartbeat channels, its output is stored on the Zero W itself.

This makes it less suitable as the sole source of evidence during a fatal system failure.

Abrupt power loss may also leave incomplete or damaged local log data.

### Deployment compatibility

The original deployed monitoring service predates the reorganized diagnostic source tree.

During the investigation, the service continued using the existing local monitor script at its original path.

The repository copy was placed under `diagnostics/zero/`.

Migration of the deployed service to the reorganized source path is a separate maintenance task.

The original working script must not be removed before its service configuration has been updated and verified.

## Service management

All continuously running diagnostic components are managed through systemd.

### Raspberry Pi Zero W services

| Service | Purpose | Normal monitoring state |
|---|---|---|
| `epaper-dashboard.service` | Production dashboard refresh loop | Enabled and active |
| `epaper-diagnostics.service` | Local system health monitor | Enabled and active |
| `zero-heartbeat.service` | Independent UDP heartbeat | Enabled and active |
| `zero-uart-heartbeat.service` | Independent UART heartbeat | Enabled and active |
| `epaper-preview-test.service` | Preview-only isolation test | Disabled and inactive |
| `dht22-stress-test.service` | Isolated HTTPS stress test | Disabled and inactive |

The preview and stress-test services are intended for manually initiated experiments rather than normal production operation.

The stress-test service explicitly conflicts with the production dashboard and preview-test services.

The diagnostic heartbeat services are configured to restart after ordinary process failures.

Automatic operating system recovery through a hardware watchdog was deliberately deferred during the investigation.

### Raspberry Pi 4 services

| Service | Purpose |
|---|---|
| `zero-udp-diagnostics.service` | Application-stage UDP event receiver |
| `zero-heartbeat-receiver.service` | Independent UDP heartbeat receiver |
| `zero-uart-receiver.service` | Continuous serial diagnostic receiver |
| `zero-https-capture.service` | Targeted HTTPS packet capture |

All four collector services remained enabled and active during the extended comparative stress test.

## Diagnostic storage and retention

The Raspberry Pi 4 stores diagnostic data in a dedicated local directory.

The following structure uses a generic deployment path:

```text
~/zero-diagnostics/
├── udp_receiver.py
├── heartbeat_receiver.py
├── uart_receiver.py
├── zero-events.log
├── zero-events.log.1
├── zero-events.log.2
├── zero-heartbeat.log
├── zero-heartbeat.log.1
├── ...
├── zero-uart.log
├── zero-uart.log.1
├── ...
├── pcap/
│   ├── zero-https.pcap00
│   ├── zero-https.pcap01
│   └── ...
└── archive/
    ├── baseline-20261202/
    ├── kernel-panic-20261203/
    └── stress-test-b-20261205/
```

The deployed receiver scripts are copied from the version-controlled repository into the diagnostic collector directory.

Runtime logs and archived evidence are maintained separately from the source code.

### Configured rolling storage

| Data source | File threshold | Total files | Approximate capacity |
|---|---:|---:|---:|
| Application-stage events | 10 MiB | 3 | 30 MiB |
| UDP heartbeat | 10 MiB | 16 | 160 MiB |
| UART diagnostics | 10 MiB | 16 | 160 MiB |
| HTTPS packet capture | 10 MB | 20 | 200 MB |

The combined configured rolling capacity is approximately 550 MiB when rounded upward.

This estimate excludes:

- Manually created investigation archives.
- Temporary serial console recordings.
- Receiver source files.
- Operating system journal data.
- The Zero W's local diagnostic CSV files.

The rotation thresholds are not strict filesystem quotas.

Individual files may slightly exceed their configured thresholds, and manually created archives are not automatically removed by the rotation mechanisms.

## Evidence preservation

Rolling logs are useful during continuous monitoring but may eventually overwrite important historical evidence.

Important investigation periods were therefore copied into separate archives before subsequent experiments.

| Archive | Purpose | Approximate size |
|---|---|---:|
| `baseline-20261202` | Extended baseline monitoring | 73 MiB |
| `kernel-panic-20261203` | Captured failure and preceding evidence | 82 MiB |
| `stress-test-b-20261205` | Extended comparative stress test | 206 MiB |

The final comparative stress-test archive contains 23 diagnostic data files.

A SHA-256 checksum manifest was generated and successfully verified for all 23 files.

An example verification command is:

```bash
sha256sum -c SHA256SUMS
```

The checksums verify the integrity of the archived copies.

They do not independently prove that every diagnostic message was received or that the archive represents an atomic snapshot of all running collectors.

Because the collectors remained active, individual files were copied at slightly different times.

The archived data must therefore be filtered using the relevant investigation timestamps and process identifiers.

## Correlation strategy

The diagnostic architecture uses multiple complementary identifiers.

| Identifier | Purpose |
|---|---|
| Collector wall-clock timestamp | Correlate events between diagnostic channels |
| Sender monotonic timestamp | Measure elapsed time independently of wall-clock adjustments |
| Process identifier | Distinguish application and monitoring processes |
| Heartbeat sequence number | Detect missing messages and process restarts |
| Linux boot identifier | Distinguish system boots |
| HTTPS request sequence number | Associate stress-test events with individual requests |
| TCP connection identifiers | Associate network packets with a particular connection |

The Raspberry Pi 4 provides a common reception-time reference for the remote diagnostic channels.

However, UDP transmission delays, serial buffering, and packet capture timing mean that collector-side timestamps do not represent perfectly synchronized source-side execution times.

Monotonic timestamps are preferred when calculating intervals between events originating from the same system boot.

The investigation correlates multiple observations rather than treating a single missing event as definitive evidence of a particular failure.

## Failure interpretation

Different diagnostic channel combinations can suggest different failure classes.

| Observation | Possible interpretation |
|---|---|
| Application events stop while both heartbeats continue | Application blocked, terminated, or waiting |
| UDP heartbeat stops while UART heartbeat continues | Network interruption or UDP monitoring failure |
| UART heartbeat stops while UDP heartbeat continues | UART monitoring or serial transport failure |
| Both heartbeat channels stop | Possible system-wide failure requiring additional evidence |
| Both heartbeats stop and a kernel panic is captured | Confirmed kernel panic |
| Server retransmissions begin without client acknowledgements | Client communication has stopped or packets are not being acknowledged |

These interpretations are diagnostic hypotheses rather than automatic classifications.

The observed kernel panic during stress test A was confirmed through direct serial console output.

## Resource overhead

The diagnostic architecture was designed for the original single-core Raspberry Pi Zero W with 512 MB of RAM.

Resource-intensive storage and packet capture operations were moved to the Raspberry Pi 4.

The Zero W primarily performs:

- Lightweight procfs and sysfs reads.
- Small UDP transmissions.
- Short UART writes.
- Low-frequency local CSV logging.
- Event-driven application instrumentation.

During baseline monitoring, average system CPU utilization was approximately 2.21%.

The UDP heartbeat process was observed using approximately 8 MiB of resident memory during an inspection.

These measurements describe the monitored system and an individual process observation, respectively.

They do not constitute a complete benchmark of diagnostic overhead.

No separate controlled comparison with every diagnostic component disabled was performed.

## Security and privacy considerations

The diagnostic infrastructure was designed for a trusted local network.

The UDP diagnostic receivers do not implement cryptographic authentication or transport encryption.

Source-address filtering is not equivalent to authentication.

The receiver services should not be exposed directly to the public internet.

Deployment-specific destination addresses and source filters should be reviewed before reusing the diagnostic scripts in another environment.

Raw logs and packet captures may contain:

- Private network addresses.
- Device identifiers.
- Hostnames.
- Connection metadata.
- System configuration details.
- Serial console output.
- Potentially sensitive application information.

These files are retained locally and are not intended for publication in the public Git repository.

Published diagnostic excerpts should be reviewed and sanitized before committing them.

## Known limitations

The current diagnostic implementation is an investigation tool rather than a production-grade telemetry platform.

Known limitations include:

- UDP messages may be lost, duplicated, or reordered.
- Missing heartbeats do not independently establish a kernel failure.
- Heartbeat collection may itself be affected by a blocked kernel interface.
- UART heartbeat and kernel output share the same serial transport.
- Nonblocking UART writes are not guaranteed to deliver every complete message.
- Pending serial data may be lost during abrupt receiver termination.
- Incomplete-line timeouts may split slowly transmitted messages.
- Collector-side timestamps include transport and scheduling delays.
- The packet capture does not decrypt HTTPS traffic.
- Rotating capture files may overwrite older evidence.
- Restarting the packet capture service may affect previously retained capture files.
- Archive checksums verify copied file integrity rather than capture completeness.
- The local monitor deployment path still requires migration to the reorganized repository structure.

These limitations are acceptable for the completed investigation but should be considered when extending or reusing the infrastructure.

## Future improvements

Possible improvements include:

- External configuration of diagnostic destination addresses and ports.
- Configurable source-address filtering.
- Explicit heartbeat process identifiers in UDP messages.
- Improved handling of partial UART writes.
- Graceful serial receiver shutdown and buffer flushing.
- Automated investigation archive creation.
- Configurable retention policies.
- Automated cross-channel correlation reports.
- Version-controlled systemd service templates.
- Deployment-path cleanup.
- Optional lightweight production monitoring profiles.
- Hardware watchdog integration after stability has been established.

These items are potential improvements rather than prerequisites for the current dashboard operation.

## Investigation outcome

The multi-channel architecture successfully preserved application events, system health measurements, serial console output, and network traffic during a fatal system failure.

The independent UART channel provided the decisive evidence that conventional network-based diagnostics could not capture.

The combination of diagnostic channels enabled the investigation to progress from an unexplained system freeze to a confirmed kernel panic and a controlled mitigation experiment.

---

[Back to investigation overview](README.md)
