# Packet Capture Analysis

[Back to investigation overview](README.md)

## Overview

Targeted network packet capture was introduced during the investigation of intermittent Raspberry Pi Zero W system freezes.

Earlier application-stage diagnostics had identified DHT22 HTTPS request execution as the final observed operation before a system failure.

The packet capture was designed to establish how far the corresponding network connections progressed and whether server-side communication continued after the monitored device became unresponsive.

During isolated HTTPS stress test A, the packet capture recorded the final network connection associated with a fatal kernel panic.

The resulting evidence was correlated with:

- Application-stage diagnostic events.
- Independent UDP system heartbeats.
- Independent UART heartbeats.
- Captured Linux kernel console output.
- Nginx access and error logs.
- uWSGI application logs.

The combination of these sources allowed the failure window to be narrowed substantially beyond what application logs alone could establish.

## Executive summary

| Finding | Observation |
|---|---|
| Final successful HTTPS request | Request 332 |
| Final unsuccessful connection | Request 333 |
| TCP connection establishment | Successful |
| Initial client payload | 517 bytes |
| Initial server payload segments | 1448, 1448, and 1200 bytes |
| Additional server payload | 568 bytes |
| Subsequent client acknowledgements | None observed |
| Server retransmissions | Observed |
| Corresponding completed HTTP request | Not found in inspected server logs |
| Kernel failure | Confirmed through independent UART capture |
| Apparent failure phase | TLS handshake |
| Exact triggering packet | Not established |

The packet capture supports a close temporal relationship between HTTPS connection activity and the captured kernel panic.

It does not independently establish that a specific packet or TLS operation caused the original kernel fault.

## Investigation objectives

The packet capture was introduced to answer the following questions:

- Did the Zero W establish a TCP connection before becoming unresponsive?
- Did the connection progress beyond TCP establishment?
- Was client data transmitted to the server?
- Did the server transmit a response?
- Did the client acknowledge subsequent server data?
- Did the server record a completed HTTP request?
- Did the server continue retransmitting after the client stopped responding?
- Could the network sequence be correlated with the independently captured kernel panic?

The objective was to characterize the final observable network activity rather than decrypt HTTPS application traffic.

## Network environment

The Raspberry Pi Zero W communicates with the DHT22 HTTPS endpoint through the local network.

The endpoint is hosted on the Raspberry Pi 4, which also serves as the independent diagnostic collector.

The Zero W uses its integrated wireless network interface.

The Raspberry Pi 4 uses its Ethernet interface for the investigated traffic.

Although the application uses HTTPS, the observed client-to-server communication remains within the local network.

The following diagram illustrates the relevant communication paths.

```mermaid
flowchart LR
    ZERO["Raspberry Pi Zero W"]
    WLAN["Local wireless network"]
    LAN["Local Ethernet network"]
    NGINX["Nginx HTTPS endpoint"]
    UWSGI["uWSGI application"]
    DHT["DHT22 sensor"]
    CAPTURE["tcpdump"]
    PCAP["Rotating PCAP files"]
    PROBE["Raspberry Pi Debug Probe"]
    UART["Independent UART receiver"]

    ZERO <--> WLAN
    WLAN <--> LAN
    LAN <--> NGINX
    NGINX <--> UWSGI
    UWSGI <--> DHT

    LAN -.-> CAPTURE
    CAPTURE --> PCAP

    ZERO -->|"GPIO UART"| PROBE
    PROBE -->|"USB serial"| UART
```

The packet capture and UART receiver operate independently of the monitored Zero W.

The diagnostic collector remains capable of recording evidence after the Zero W has stopped responding.

## Address sanitization

The actual deployment-specific IP addresses are intentionally omitted from the public documentation.

The following documentation-only addresses are used in illustrative commands:

| Device | Example address |
|---|---|
| Raspberry Pi Zero W | `192.0.2.20` |
| Raspberry Pi 4 HTTPS endpoint | `192.0.2.10` |

These addresses belong to the TEST-NET-1 documentation range.

They are placeholders and must be replaced with the appropriate local addresses when reproducing the capture configuration.

The TCP source ports and packet timestamps included in the failure analysis originate from the previously inspected diagnostic evidence.

## Packet capture implementation

The packet capture was implemented using `tcpdump` on the Raspberry Pi 4.

The installed version was:

| Component | Version |
|---|---|
| tcpdump | 4.99.5 |
| libpcap | 1.10.5 |

Only the required diagnostic package was installed.

No general operating system upgrade was performed as part of the packet capture setup.

The selected capture interface was:

```text
eth0
```

The capture filter was restricted to TCP port 443 traffic between the monitored Zero W and the Raspberry Pi 4 HTTPS endpoint.

An illustrative capture command is:

```bash
tcpdump -i eth0 -nn -p -s 0 -U \
    -C 10 -W 20 \
    -w zero-https.pcap \
    'host 192.0.2.20 and host 192.0.2.10 and tcp port 443'
```

### Capture options

| Option | Purpose |
|---|---|
| `-i eth0` | Select the Ethernet capture interface |
| `-nn` | Disable hostname and service-name resolution |
| `-p` | Avoid enabling promiscuous mode |
| `-s 0` | Capture complete packets up to the configured snapshot limit |
| `-U` | Flush captured packets to the output file promptly |
| `-C 10` | Rotate files at approximately 10 million bytes |
| `-W 20` | Retain a rotating set of up to 20 capture files |
| `-w` | Write packets to a binary capture file |

The capture filter limits the amount of unrelated network traffic collected.

Because the Raspberry Pi 4 is itself the HTTPS endpoint, promiscuous capture is not required for observing the investigated client-to-server traffic.

The filter excludes DNS requests and other unrelated network protocols.

Consequently, the resulting capture cannot independently explain failures occurring during DNS resolution.

## Automated capture service

The continuous packet capture was managed through:

```text
zero-https-capture.service
```

An illustrative version of the deployed systemd configuration is:

```ini
[Unit]
Description=Targeted Raspberry Pi Zero W HTTPS packet capture
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
UMask=0077
ExecStart=/usr/bin/tcpdump -i eth0 -nn -p -s 0 -U -C 10 -W 20 -Z pi -w /home/pi/zero-diagnostics/pcap/zero-https.pcap "host 192.0.2.20 and host 192.0.2.10 and tcp port 443"
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

The username, directory, and IP addresses in this example are illustrative.

The actual deployment uses the corresponding local configuration values.

The `-Z` option instructs tcpdump to drop privileges to the specified user after opening the capture device and before opening the output files.

The service uses a restrictive file creation mask.

The capture directory was configured with restricted access.

The service was enabled and started on 2026-12-02 at approximately 22:59:19 EET.

## Capture retention

The configured capture ring retains up to 20 files.

Each file has a rotation threshold of approximately 10 MB.

The total configured rolling capacity is therefore approximately 200 MB.

The actual file sizes may slightly exceed the configured rotation threshold.

The capture files use names similar to:

```text
zero-https.pcap00
zero-https.pcap01
zero-https.pcap02
...
zero-https.pcap19
```

The ring is intended to preserve recent network activity without allowing unrestricted storage growth.

Important investigation periods must be archived before older capture files are overwritten.

Restarting the capture service may also affect previously retained files.

Existing evidence should therefore be preserved before changing or restarting the capture configuration.

## Initial endpoint inspection

Before the extended stress tests, the DHT22 HTTPS endpoint was inspected.

The endpoint was found to perform a physical sensor measurement for each application request.

The server-side application used a single worker and supported repeated sensor-reading attempts.

An unsuccessful sensor measurement could produce an HTTP 503 response.

One initial HTTPS inspection returned the following measurements:

| Metric | Recorded value |
|---|---:|
| HTTP status | 503 |
| DNS resolution time | 0.005013 s |
| TCP connection time | 0.013646 s |
| TLS connection time | 0.229158 s |
| Time to first response byte | 7.735919 s |
| Total request time | 7.736418 s |

The curl timing fields represent cumulative times measured from the beginning of the request.

They must not be added together as independent operation durations.

This observation demonstrated that the endpoint could return an ordinary application-level error after several seconds of sensor processing.

Such an HTTP response should not cause a fatal operating system failure on the client.

The observation also provided useful context for interpreting later HTTP 503 responses during the comparative stress test.

## Capture validation

The packet capture configuration was validated before the extended experiment.

A successful manual HTTPS request was recorded on 2026-12-02 at approximately 22:58 EET.

The request completed with HTTP status 200 and a total elapsed time of approximately 0.590 seconds.

The capture showed normal TCP connection establishment, encrypted data exchange, and connection termination.

After the continuous capture service was started, three additional manual HTTPS requests were performed.

| Request | HTTP status | Total elapsed time |
|---|---:|---:|
| 1 | 200 | 0.585493 s |
| 2 | 200 | 0.588828 s |
| 3 | 200 | 0.611664 s |

The corresponding capture contained 69 packets and three TCP SYN packets initiating connections.

Normal connection termination was observed.

A subsequent two-minute validation of the standalone stress-test application completed four successful HTTPS requests.

Four TCP connection establishment attempts were observed.

Both independent heartbeat channels remained active.

These checks established that the capture configuration could record the relevant HTTPS traffic before the extended failure reproduction experiment.

## Analysis methodology

The packet capture was analyzed by correlating TCP connections with application-stage request events.

The stress-test application records:

- Request sequence number.
- Process identifier.
- Monotonic timestamp.
- HTTP response status.
- Elapsed request time.
- Request completion status.

The packet capture provides:

- Packet timestamps.
- Source and destination addresses.
- TCP source and destination ports.
- TCP flags.
- Sequence and acknowledgement information.
- TCP payload lengths.
- Retransmission behavior.
- Connection termination behavior.

Server-side application logs provide additional evidence of completed HTTP requests.

The independent UART console provides direct evidence of kernel faults.

No single diagnostic source is treated as sufficient to reconstruct the entire failure.

### Example capture inspection

A saved capture file can be inspected using:

```bash
tcpdump -nn -tttt -r zero-https.pcap00
```

Traffic involving a particular client-side TCP port can be isolated using:

```bash
tcpdump -nn -tttt -r zero-https.pcap00 \
    'tcp port 48640'
```

TCP connection initiation can be inspected using:

```bash
tcpdump -nn -tttt -r zero-https.pcap00 \
    'tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn'
```

The relevant capture filename depends on the rotation state and the archived investigation interval.

These commands are illustrative inspection procedures rather than a complete automated analysis pipeline.

## Timestamp interpretation

All local wall-clock timestamps in this document use Eastern European Time (EET, UTC+02:00).

Packet capture timestamps originate from the Raspberry Pi 4.

Application-stage monotonic timestamps originate from the Raspberry Pi Zero W.

UART log reception timestamps originate from the Raspberry Pi 4, while the embedded kernel timestamps originate from the Zero W.

These timestamp sources serve different purposes.

| Timestamp source | Primary use |
|---|---|
| Packet capture wall-clock timestamp | Network event ordering |
| Collector application-event timestamp | Correlation with received application events |
| Application monotonic timestamp | Application-side elapsed time |
| Kernel monotonic timestamp | Kernel fault event timing |
| UART reception timestamp | Correlation with the collector's other logs |

Packet capture timestamps provide detailed ordering of the observed network events.

However, timestamps from different diagnostic channels may include different transport, buffering, and scheduling delays.

The microsecond precision displayed in packet capture output does not imply equivalent cross-channel synchronization accuracy.

The event correlation therefore distinguishes precise ordering within an individual source from approximate alignment between different sources.

## Stress test A

The first extended isolated HTTPS stress test began on 2026-12-02 at approximately 23:08:51 EET.

The application repeatedly requested DHT22 measurements using the existing HTTPS endpoint.

A 30-second delay was applied after each completed request.

The workload excluded dashboard rendering, physical display updates, and measurement cache operations.

The test completed 332 successful requests before a fatal kernel panic occurred during request 333.

The final successful connection and the following unsuccessful connection were examined in detail.

See [HTTPS stress testing](https-stress-test.md) for the complete test configuration.

## Final successful request — Sequence 332

The final successful application request completed on 2026-12-03 at approximately 02:01:18 EET.

The application reported:

```text
Request sequence: 332
HTTP status: 200
Elapsed request time: approximately 0.663 seconds
Successful requests: 332
Handled failures: 0
```

The associated client-side TCP source port was:

```text
41628
```

The packet capture showed a complete connection lifecycle.

The observed connection included:

1. TCP connection establishment.
2. Initial client data consistent with TLS negotiation.
3. Server-side handshake data.
4. Continued bidirectional encrypted communication.
5. Client payload consistent with an application request.
6. Server payload consistent with an application response.
7. Orderly TCP connection termination.

A client payload of 183 bytes and a subsequent server payload of 562 bytes were observed during the successful connection.

These payloads are consistent with encrypted application request and response activity.

The payloads were not decrypted, so their exact HTTP contents were not independently established from the packet capture.

The application-stage events and server-side logs confirm that the corresponding HTTP request completed successfully.

## Final unsuccessful connection — Sequence 333

Approximately 30 seconds after the final successful request, the stress-test application began request 333.

The final application-stage event was:

```text
DHT22_STRESS_HTTP_START seq=333
```

The associated application monotonic timestamp was:

```text
14773.311
```

The application did not produce a subsequent HTTP completion event.

The final observed TCP connection used the following client-side source port:

```text
48640
```

The connection was examined to determine the last successful network exchange before the kernel panic.

## TCP connection establishment

The final connection began with a normal TCP three-way handshake.

| Local time | Direction | TCP event |
|---|---|---|
| 02:01:48.727625 | Zero W to Pi 4 | SYN |
| 02:01:48.727824 | Pi 4 to Zero W | SYN-ACK |
| 02:01:48.733826 | Zero W to Pi 4 | ACK |

The interval between the initial SYN and the server's SYN-ACK was approximately 0.199 milliseconds at the capture point.

The interval between the SYN and the client's final handshake ACK was approximately 6.201 milliseconds.

These intervals describe the server-side captured packet sequence.

They are not independent measurements of wireless propagation delay or the complete client-side connection establishment process.

The observed three-way handshake confirms that the connection progressed beyond initial TCP establishment.

At this stage, the Zero W was still participating in bidirectional TCP communication.

## Initial client payload

Following TCP connection establishment, the Zero W transmitted a payload of 517 bytes.

| Local time | Direction | Event |
|---|---|---|
| 02:01:48.917638 | Zero W to Pi 4 | TCP payload, 517 bytes |
| 02:01:48.917795 | Pi 4 to Zero W | TCP acknowledgement |

The initial client payload appeared approximately 183.812 milliseconds after the final ACK of the TCP three-way handshake.

The server acknowledged the payload approximately 0.157 milliseconds after it was observed at the capture point.

Given the connection's HTTPS destination and its position immediately after TCP establishment, the payload is consistent with the beginning of a TLS handshake.

It is likely to contain a TLS ClientHello.

However, the original analysis did not independently decode the TLS record contents.

The ClientHello interpretation is therefore based on the observed protocol context and payload characteristics rather than a verified TLS message dissection.

## Server-side data transmission

The server subsequently transmitted several TCP payload segments.

| Local time | Direction | TCP payload length |
|---|---|---:|
| 02:01:48.920931–02:01:48.920959 | Pi 4 to Zero W | 1448 bytes |
| 02:01:48.920931–02:01:48.920959 | Pi 4 to Zero W | 1448 bytes |
| 02:01:48.920931–02:01:48.920959 | Pi 4 to Zero W | 1200 bytes |
| 02:01:48.934801 | Pi 4 to Zero W | 568 bytes |

The first three payload segments contain a combined total of:

```text
1448 + 1448 + 1200 = 4096 bytes
```

Including the additional 568-byte payload, the observed server-side transmission totals 4664 payload bytes before counting retransmitted data.

The first server payload was observed approximately 3.293 milliseconds after the initial client payload.

The observed server-side data is consistent with the response phase of TLS negotiation.

The exact TLS records, certificate contents, and handshake message boundaries were not independently decoded.

TCP payload segment boundaries must not be interpreted as TLS message boundaries.

A TLS record may span multiple TCP segments, and a TCP segment may contain data belonging to more than one TLS record.

## Loss of client acknowledgements

Following the initial client payload, no subsequent client acknowledgement was observed for the server-side payload transmission.

This distinguishes the final connection from the preceding successful connection.

The server continued transmitting data, but the client stopped participating in the observed TCP exchange.

An additional transmission of the 568-byte payload was observed at approximately:

```text
02:01:48.954413
```

The server subsequently retransmitted earlier unacknowledged TCP data.

The capture establishes that the expected client acknowledgements were absent at the server-side observation point.

It does not independently establish whether:

- The original server packets reached the wireless chipset.
- The packets reached the Linux networking stack.
- The wireless driver processed the packets.
- An acknowledgement was generated but not transmitted.
- An acknowledgement was transmitted but lost before reaching the collector.
- The kernel failed before the acknowledgement could be generated.

The independent UART kernel panic provides essential additional evidence for interpreting this loss of communication.

## Server retransmission sequence

Following the loss of client acknowledgements, the server repeatedly retransmitted the initial unacknowledged 1448-byte payload segment.

The previously inspected retransmission timestamps were:

| Local time | Elapsed since initial server payload |
|---|---:|
| 02:01:49.166444 | Approximately 0.246 s |
| 02:01:49.614460 | Approximately 0.694 s |
| 02:01:50.478436 | Approximately 1.558 s |
| 02:01:52.174443 | Approximately 3.254 s |
| 02:01:55.534442 | Approximately 6.614 s |
| 02:02:02.446463 | Approximately 13.526 s |
| 02:02:16.014473 | Approximately 27.094 s |
| 02:02:42.894482 | Approximately 53.974 s |

The elapsed values use the initial server payload timestamp of approximately 02:01:48.920931 as their reference.

The intervals between these observed retransmissions increased over time.

This behavior is consistent with TCP retransmission timeout backoff.

The packet capture does not establish the server's complete internal TCP timer state or congestion-control state.

The important observation is that the server continued attempting to deliver unacknowledged data after the Zero W stopped responding.

### Retransmission intervals

| Consecutive observed retransmissions | Interval |
|---|---:|
| First to second | 0.448 s |
| Second to third | 0.864 s |
| Third to fourth | 1.696 s |
| Fourth to fifth | 3.360 s |
| Fifth to sixth | 6.912 s |
| Sixth to seventh | 13.568 s |
| Seventh to eighth | 26.880 s |

The increasing intervals are consistent with an approximately exponential retransmission backoff pattern.

These are intervals between the listed retransmissions of the selected payload segment, not a complete list of every TCP packet transmitted by the server.

## Simplified connection sequence

```mermaid
sequenceDiagram
    participant Z as Raspberry Pi Zero W
    participant S as Raspberry Pi 4 HTTPS server
    participant U as Independent UART collector

    Z->>S: SYN
    S->>Z: SYN-ACK
    Z->>S: ACK

    Z->>S: Initial payload, 517 bytes
    S->>Z: ACK

    S->>Z: Payload, 1448 bytes
    S->>Z: Payload, 1448 bytes
    S->>Z: Payload, 1200 bytes
    S->>Z: Additional payload, 568 bytes

    Note over Z,S: No subsequent client ACK observed
    Z-->>U: Kernel fault and panic output

    loop Server retransmission attempts
        S-->>Z: Retransmitted unacknowledged data
    end

    Note over Z: System remains unresponsive
```

The diagram illustrates the principal observed communication sequence.

It omits individual packets and does not represent exact cross-channel timing.

The placement of the kernel panic output indicates the associated failure interval rather than a proven packet-level causal ordering.

## Comparison with the preceding successful connection

| Characteristic | Request 332 | Request 333 |
|---|---|---|
| Client TCP source port | 41628 | 48640 |
| TCP three-way handshake | Completed | Completed |
| Initial client TLS-like payload | Observed | Observed |
| Server-side TLS-like payload | Observed | Observed |
| Continued client acknowledgements | Observed | Not observed |
| Subsequent bidirectional application traffic | Observed | Not established |
| HTTP completion event | Present | Absent |
| Completed server-side HTTP request | Present | Not found |
| Normal TCP termination | Observed | Not observed |
| Kernel panic | Not observed | Confirmed |

The preceding successful connection demonstrated that the client and server could complete the HTTPS exchange normally.

The final unsuccessful connection progressed through TCP establishment and into an apparent TLS handshake.

The divergence occurred when the client stopped acknowledging subsequent server data.

This is consistent with the independently observed system failure.

It does not establish that the server transmitted malformed data or that the TLS implementation was defective.

## Server-side HTTP log correlation

The Raspberry Pi 4 hosts the DHT22 measurement endpoint through Nginx and a uWSGI application.

The server logs were inspected to determine whether the final unsuccessful connection resulted in a completed HTTP request.

### Last successful Nginx request

The final successful request was recorded at approximately:

```text
2026-12-03 02:01:18 EET
```

The relevant request characteristics were:

| Field | Value |
|---|---|
| Method | GET |
| Endpoint | `/api/lab_temp` |
| HTTP version | HTTP/1.1 |
| Response status | 200 |
| Logged response body size | 81 bytes |
| User agent | `python-requests/2.25.1` |

The deployment-specific client address is omitted.

The server-side record is consistent with the successful application-stage event for request 332.

### Last successful uWSGI request

The corresponding uWSGI application log reported:

| Field | Value |
|---|---|
| Request time | 2026-12-03 02:01:18 EET |
| HTTP status | 200 |
| Generated response size | 51 bytes |
| Application processing time | 352 ms |

The application processing time is not equivalent to the complete client-side HTTPS request duration.

The client-side duration also includes connection establishment, TLS negotiation, network communication, and other client-side operations.

The different byte counts reported by Nginx and uWSGI originate from different logging layers.

The reason for the difference was not independently established during the investigation.

These values are retained as observed rather than assumed to represent identical measurements.

### Request 333

No corresponding completed HTTP request was found in the inspected Nginx or uWSGI logs.

No matching Nginx error-log entry was identified during the inspection.

This supports the interpretation that the connection failed before a completed application-level request was recorded.

However, the absence of a completed access-log entry does not independently prove that no HTTP request bytes reached any server component.

Logging behavior depends on request processing, connection termination, and server configuration.

The packet sequence provides additional evidence that the connection stopped during the apparent TLS handshake.

## Correlation with kernel diagnostics

The final application-stage event contained the following monotonic timestamp:

```text
14773.311
```

The independent UART receiver subsequently captured a kernel fault report beginning at:

```text
14773.639421
```

The fatal kernel panic message appeared at:

```text
14773.963892
```

The captured kernel output included:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

The beginning of the captured kernel fault report occurred approximately 328 milliseconds after the application recorded the start of request 333.

The fatal kernel panic message occurred approximately 653 milliseconds after the application event.

The active workqueue involved the Broadcom wireless driver's SDIO data-processing path.

See [Kernel panic analysis](kernel-panic-analysis.md) for the complete interpretation of the captured kernel output.

## Cross-channel wall-clock correlation

The Raspberry Pi 4 recorded application-stage events, network packets, UDP heartbeats, and UART output.

The following table combines selected collector-side observations.

| Local time | Diagnostic source | Observation |
|---|---|---|
| 02:01:48.243 | UDP heartbeat receiver | Final received system heartbeat |
| 02:01:48.269 | UART receiver | Final received UART heartbeat |
| 02:01:48 | Application-stage receiver | Request 333 started |
| 02:01:48.727625 | Packet capture | TCP SYN |
| 02:01:48.727824 | Packet capture | TCP SYN-ACK |
| 02:01:48.733826 | Packet capture | TCP ACK |
| 02:01:48.917638 | Packet capture | Initial client payload |
| 02:01:48.920931 | Packet capture | Initial server payload |
| Approximately 02:01:48.922–02:01:48.939 | UART receiver | Initial kernel Oops output received |
| 02:01:48.934801 | Packet capture | Additional server payload |
| 02:01:48.954413 | Packet capture | Additional payload transmission |
| 02:01:49.166444 | Packet capture | First listed retransmission of initial payload |
| Approximately 02:01:49.249–02:01:49.257 | UART receiver | Fatal panic output received |
| 02:02:42.894482 | Packet capture | Final listed retransmission |

The application-stage receiver records timestamps with second-level precision.

The UART receiver records reception timestamps with millisecond precision.

The packet capture displays timestamps with microsecond precision.

The apparent proximity between the initial server payload transmission and the received kernel fault output is noteworthy.

However, UART reception occurs after kernel message generation and is affected by serial transmission and buffering.

The approximately millisecond-scale difference between these collector-side observations cannot establish the exact order of the underlying client-side events.

The captured evidence supports temporal correlation, not proof that a particular server packet triggered the fault.

## System health correlation

The final UDP heartbeat preceding the failure reported:

| Metric | Recorded value |
|---|---:|
| CPU utilization | 2.97% |
| I/O wait | 0% |
| One-minute load average | 0.01 |
| Available memory | Approximately 377.6 MiB |
| CPU temperature | 38.5 °C |
| Blocked processes | 0 |
| Network interface errors | 0 |
| Network interface dropped packets | 0 |

No obvious resource exhaustion or excessive operating temperature was observed.

The final UART heartbeat also indicated normal user-space execution shortly before the request began.

Both heartbeat channels subsequently stopped.

The independent UART console then provided direct evidence of a fatal kernel panic.

This combination distinguishes the observed failure from an ordinary unsuccessful HTTPS request or temporary wireless communication interruption.

## Interpretation of the apparent TLS failure phase

The observed connection sequence supports the interpretation that the system failed during TLS negotiation.

The evidence includes:

- Successful TCP connection establishment.
- Initial client payload consistent with a TLS ClientHello.
- Server acknowledgement of the initial client payload.
- Subsequent server data consistent with TLS handshake activity.
- No further observed client acknowledgements.
- No corresponding completed HTTP request in the inspected server logs.
- A kernel panic captured during the same failure interval.

The HTTPS payload was not decrypted.

The TLS records were not independently dissected during the original analysis.

The exact handshake message at which the client failed therefore remains unverified.

The term "apparent TLS handshake" is used throughout this documentation to distinguish the supported interpretation from a fully decoded protocol-level diagnosis.

## What the capture establishes

The packet capture directly establishes that:

- The final TCP connection reached the Raspberry Pi 4.
- The server responded to the connection attempt.
- The TCP three-way handshake completed.
- The client transmitted an initial payload.
- The server acknowledged that payload.
- The server transmitted additional data.
- No subsequent client acknowledgements were observed.
- The server retransmitted unacknowledged data.
- The preceding successful connection exhibited normal bidirectional communication.

The combined diagnostic evidence additionally establishes that the Zero W experienced a fatal kernel panic during the associated HTTPS request.

## What the capture does not establish

The available packet capture does not independently establish:

- The exact packet that triggered the kernel fault.
- Whether any particular server packet reached the Zero W.
- The exact TLS handshake message being processed.
- A malformed TLS record.
- A defective server certificate.
- A Python Requests implementation defect.
- A TLS library implementation defect.
- A specific `brcmfmac` source-code defect.
- A physical wireless chipset defect.
- A physical RAM defect.
- An SDIO electrical fault.
- Insufficient SoC operating voltage as the definitive root cause.

The packet capture was collected at the server-side Ethernet interface.

It does not provide direct visibility into wireless radio reception, SDIO bus transactions, or the client's internal kernel memory state.

## Relationship to the DHT22 sensor

The DHT22 measurement endpoint can return HTTP 503 when a valid physical sensor measurement cannot be obtained.

This behavior was observed during preliminary endpoint inspection and during the subsequent comparative stress test.

The captured kernel panic occurred before a completed HTTP request corresponding to request 333 was recorded.

The available evidence therefore does not support a direct causal relationship between a failed DHT22 sensor measurement and the captured kernel panic.

The sensor endpoint served as a repeatable network workload.

Its HTTPS communication exposed the observed failure condition, but the physical sensor itself was not established as the underlying cause.

## Relationship to the wireless driver

The kernel fault report identified:

```text
brcmf_sdio_dataworker [brcmfmac]
```

The packet capture simultaneously showed an interruption of the client's TCP communication.

These observations are consistent with a failure occurring while the kernel was handling wireless subsystem activity.

However, the wireless driver execution context does not independently establish that the driver originated the invalid memory state.

A kernel or hardware fault may become visible during wireless processing even if its underlying cause originated elsewhere.

The packet capture therefore supports the relevance of the wireless subsystem without proving a specific driver defect.

## Comparative stress test B

Following the captured kernel panic, a small core voltage adjustment was evaluated.

The reported core voltage increased from 1.3500 V to 1.4000 V using:

```ini
over_voltage=2
```

The original hardware and HTTPS workload were retained.

The packet capture service remained active during the extended comparative test.

Test B remained operational for approximately 41 hours and 25 minutes.

| Metric | Result |
|---|---:|
| Requests started | 4,771 |
| Completed requests | 4,770 |
| Successful requests | 4,767 |
| HTTP 503 responses | 2 |
| Connection timeouts | 1 |
| Observed kernel panics | 0 |

The final request was interrupted by the intentional service stop and is excluded from the completed-request total.

The two HTTP 503 responses and the connection timeout were handled by the application.

No kernel panic or unexpected system reboot was observed during the completed test interval.

The comparative test was manually stopped before its planned 72-hour duration.

The complete test B packet capture was preserved for potential further analysis.

A comprehensive packet-by-packet comparison of every connection from test B has not been performed.

The current conclusions therefore rely on the observed application results, system health monitoring, UART inspection, and continued system availability.

See [HTTPS stress testing](https-stress-test.md).

## Capture rotation during test B

The extended comparative workload generated sufficient network traffic to exercise the packet capture rotation mechanism.

At the end of the observation period, five capture files were present.

The archived capture data occupied approximately 39 MiB.

Four files were close to the configured rotation threshold, while the final active file was smaller.

This confirmed that the capture service could rotate files during extended operation.

The configured ring capacity was sufficient to retain the observed comparative test traffic at the recorded capture volume.

However, capture retention depends on traffic volume rather than elapsed time.

A more intensive workload could cause older files to be overwritten sooner.

## Evidence preservation

### Failure archive

The packet capture associated with the kernel panic was preserved in:

```text
~/zero-diagnostics/archive/kernel-panic-20261203/pcap/
```

The archived packet capture data occupied approximately 2.6 MiB.

The complete failure archive, including application-stage events, heartbeat logs, and UART diagnostics, occupied approximately 82 MiB.

The archive was created before recovering the failed Zero W.

A separate SHA-256 checksum manifest was not generated for this initial archive at the time of creation.

### Comparative test archive

The extended comparative test capture was preserved in:

```text
~/zero-diagnostics/archive/stress-test-b-20261205/pcap/
```

The packet capture portion occupied approximately 39 MiB.

The complete comparative archive contained 23 diagnostic data files and occupied approximately 206 MiB.

A SHA-256 checksum manifest was generated and verified successfully for all 23 data files.

The checksums establish the integrity of the archived copies.

They do not independently establish that every packet was captured.

The collectors remained active during archival.

The archived files therefore do not constitute an atomic snapshot of all diagnostic channels.

Some capture data may precede or follow the exact comparative test interval.

## Capture completeness and limitations

Packet capture is an observational technique with several limitations.

### Capture point

The traffic was observed on the Raspberry Pi 4 Ethernet interface.

The capture does not directly observe:

- Wireless radio frames.
- Wireless retransmissions at the radio layer.
- Wireless chipset internal state.
- SDIO bus transactions.
- Client-side driver processing.
- Client-side kernel memory accesses.

A server-side TCP transmission is not proof of successful reception by the Zero W.

### Encryption

The captured HTTPS traffic contains encrypted application data.

The original analysis did not decrypt TLS application payloads.

TLS message interpretations were based on the observed protocol sequence and payload characteristics.

### Packet capture completeness

No complete capture-loss assessment was performed for the archived investigation periods.

The absence of a captured packet must therefore be interpreted in combination with the other diagnostic channels.

The independent kernel panic and cessation of both heartbeat channels provide additional evidence that the missing client acknowledgements were associated with a genuine system failure.

### Network offloading

Packet capture on a host interface may be affected by network offloading and the location of the capture point within the networking stack.

Observed TCP segment boundaries should not automatically be interpreted as exact wireless frame boundaries.

### Timestamp alignment

Packet capture, application events, and UART reception have different timing characteristics.

Displayed timestamp precision does not establish equivalent synchronization accuracy between channels.

### Storage rotation

Older packet capture files may be overwritten when the configured ring reaches capacity.

Important evidence must be archived before rotation removes the relevant files.

## Security and privacy considerations

Raw packet captures may contain sensitive deployment information even when the application traffic is encrypted.

Potentially exposed information includes:

- Private IP addresses.
- TCP connection metadata.
- Connection timing.
- TLS handshake information.
- Certificate information.
- Server names where exposed by the negotiated protocol.
- Encrypted application payloads.
- Network activity patterns.

The original packet capture files are retained locally and are not intended for publication in the public Git repository.

Only selected packet characteristics and reviewed diagnostic excerpts are included in this documentation.

The capture directory uses restricted filesystem permissions.

Any future publication of packet capture excerpts should include an explicit privacy review.

## Potential future analysis

The preserved packet captures provide opportunities for further investigation without immediately repeating the failure reproduction experiment.

Possible additional analysis includes:

- Detailed TLS record dissection using Wireshark or tshark.
- Verification of the initial ClientHello interpretation.
- Identification of visible TLS handshake message types.
- Comparison of successful and unsuccessful handshake sequences.
- TCP sequence and acknowledgement analysis.
- Retransmission classification.
- TCP round-trip timing analysis.
- Examination of connection timeout behavior during test B.
- Automated correlation with application request sequence numbers.
- Statistical comparison of connection establishment behavior.
- Capture completeness assessment where sufficient metadata is available.

These analyses have not been completed as part of the current documentation.

Some encrypted TLS handshake contents may remain inaccessible without additional session key material.

No additional stress test is required merely to preserve or inspect the existing archived evidence.

## Conclusion

The targeted server-side packet capture successfully preserved the final network activity associated with the Raspberry Pi Zero W kernel panic.

The final connection completed TCP establishment and progressed into an exchange consistent with TLS negotiation.

The server transmitted additional data, but no subsequent client acknowledgements were observed.

The server continued retransmitting unacknowledged TCP data after the monitored device became unresponsive.

The independent UART diagnostic channel captured a fatal kernel paging fault in the context of the Broadcom wireless driver's SDIO data-processing workqueue.

The application-stage events, server-side logs, heartbeat measurements, packet capture, and kernel output collectively establish a coherent failure sequence.

The evidence supports the interpretation that the system failed during the apparent TLS handshake.

The precise triggering packet, underlying memory corruption mechanism, and definitive root cause remain unresolved.

## References

- [tcpdump documentation](https://www.tcpdump.org/manpages/tcpdump.1.html)
- [RFC 9293 — Transmission Control Protocol](https://www.rfc-editor.org/rfc/rfc9293)
- [RFC 6298 — Computing TCP's Retransmission Timer](https://www.rfc-editor.org/rfc/rfc6298)
- [RFC 8446 — The Transport Layer Security Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [RFC 5737 — IPv4 Address Blocks Reserved for Documentation](https://www.rfc-editor.org/rfc/rfc5737)

## Related documentation

- [Investigation timeline](investigation-timeline.md)
- [Diagnostic architecture](diagnostic-architecture.md)
- [Hardware setup](hardware-setup.md)
- [Baseline stability test](baseline-test.md)
- [HTTPS stress testing](https-stress-test.md)
- [Kernel panic analysis](kernel-panic-analysis.md)
- [Resolution and mitigation](resolution.md)

---

[Back to investigation overview](README.md)
