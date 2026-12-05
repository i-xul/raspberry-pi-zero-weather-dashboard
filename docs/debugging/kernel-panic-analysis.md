# Kernel Panic Analysis

[Back to investigation overview](README.md)

## Overview

On 2026-12-03, an intermittent Raspberry Pi Zero W system freeze was successfully reproduced using an isolated HTTPS stress workload.

An independent UART diagnostic connection captured a Linux kernel paging fault followed by a fatal kernel panic.

This was the decisive breakthrough in the investigation.

Until this point, the observed system freezes could not be conclusively distinguished from wireless connectivity failures, application deadlocks, driver problems, or other system-level faults.

The captured kernel output established that at least one reproduced failure was a fatal operating system kernel failure.

The active kernel workqueue involved the Broadcom wireless driver's SDIO data-processing path.

Subsequent investigation identified related upstream reports and motivated a controlled core voltage adjustment.

## Executive summary

| Finding | Observation |
|---|---|
| Failure classification | Confirmed kernel panic |
| Hardware platform | Broadcom BCM2835 |
| Kernel version | `6.1.21+ #1642` |
| Architecture | ARMv6 |
| Initial fault | Kernel paging request failure |
| Faulting virtual address | `0xc0fe9ab8` |
| Page directory diagnostic | `00e0041e(bad)` |
| Internal error | `Oops: 8000000d` |
| Active kernel worker | `kworker/u3:0` |
| Active workqueue | `brcmf_wq/mmc1:0001:1` |
| Workqueue function | `brcmf_sdio_dataworker` |
| Associated module | `brcmfmac` |
| Final panic reason | Fatal exception in interrupt |
| Application operation | DHT22 HTTPS request |
| Request sequence | 333 |
| Successful preceding requests | 332 |
| Observed stress-test duration | Approximately 2 h 53 min |
| CPU temperature before failure | 38.5 °C |
| Available memory before failure | Approximately 377.6 MiB |

The captured evidence identifies the failure context but does not conclusively identify the original cause of the invalid kernel memory access.

## System environment

The monitored system used the following configuration.

| Parameter | Value |
|---|---|
| Device | Raspberry Pi Zero W |
| SoC | Broadcom BCM2835 |
| CPU architecture | ARMv6 |
| Memory | 512 MB |
| Operating system | Raspberry Pi OS Bullseye, 32-bit |
| Linux kernel | `6.1.21+ #1642` |
| Kernel build date | 2023-04-03 |
| Wireless chipset family | Broadcom BCM43430 |
| Wireless kernel module | `brcmfmac` |
| Wireless transport | SDIO |
| Wireless power saving | Enabled |
| Core voltage configuration | Original default configuration |
| Reported core voltage | 1.3500 V |
| Observed ARM clock | Approximately 1 GHz |
| Additional cooling | None |

The reported core voltage and operating clock were inspected following recovery from the failure and before the subsequent configuration adjustment.

The original power supply, USB power cable, microSD card, and physical e-paper display remained connected.

No physical display updates were performed during the isolated stress test.

## Why previous diagnostics were insufficient

Earlier system freezes produced a consistent set of externally observable symptoms:

- SSH connections became unavailable.
- ICMP requests received no responses.
- ARP resolution failed.
- The activity LED remained continuously illuminated.
- Normal remote recovery was impossible.
- A physical power cycle was required.

These symptoms indicated a severe failure but did not independently establish that the Linux kernel had crashed.

Application-stage diagnostics narrowed the failure window to DHT22 HTTPS request execution.

However, the application-stage logger and UDP heartbeat both depended on continued operating system and wireless network functionality.

A failure affecting the wireless subsystem could therefore interrupt both diagnostic channels without revealing the underlying kernel state.

The independent UART connection addressed this limitation.

## Independent kernel console capture

The Raspberry Pi Zero W's hardware UART was connected to a Raspberry Pi Debug Probe.

The Debug Probe was connected through USB to a separate Raspberry Pi 4 diagnostic collector.

The Linux kernel console and an independent user-space UART heartbeat shared the serial output interface.

The Raspberry Pi 4 continuously recorded this output with collector-side timestamps.

Unlike SSH or UDP logging, this diagnostic channel did not require the Zero W's wireless network interface to remain operational.

The collector continued operating after the monitored device failed.

This allowed the kernel fault report to be preserved outside the failed system.

See [Hardware setup](hardware-setup.md) for the physical connection and [Diagnostic architecture](diagnostic-architecture.md) for the receiver implementation.

## Failure reproduction

The isolated HTTPS stress test was started on 2026-12-02 at approximately 23:08:51 EET.

The workload repeatedly requested DHT22 measurements from the existing local HTTPS endpoint.

A 30-second delay was applied after each completed request.

The workload deliberately excluded:

- COSY BARO data retrieval.
- Dashboard image rendering.
- PNG preview generation.
- Atmospheric pressure history processing.
- Measurement cache reads and writes.
- E-paper driver initialization.
- Physical display updates.
- Active SPI display communication.

The standalone workload successfully completed 332 HTTPS requests before the fatal failure occurred during request 333.

The failure therefore did not require execution of the complete weather dashboard application.

The physical display remained electrically connected, so the experiment does not independently exclude every possible electrical interaction involving the connected hardware.

See [HTTPS stress testing](https-stress-test.md) for the complete workload description.

## Captured kernel output

The following excerpt contains the principal diagnostic lines from the captured kernel fault report.

Intermediate register values, module listings, and other diagnostic lines are omitted for readability.

The kernel timestamps are monotonic timestamps originating from the monitored system.

```text
[14773.639421] 8<--- cut here ---
[14773.642542] Unable to handle kernel paging request at virtual address c0fe9ab8
[14773.649791] [c0fe9ab8] *pgd=00e0041e(bad)
[14773.653834] Internal error: Oops: 8000000d [#1] ARM

...

[14773.716336] CPU: 0 PID: 59 Comm: kworker/u3:0 Tainted: G         C         6.1.21+ #1642
[14773.724453] Hardware name: BCM2835
[14773.727868] Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]
[14773.735456] PC is at 0xc0fe9ab8
[14773.738617] LR is at 0xc2f22844

...

[14773.953141] Code: 248d9b8b 1a26b89f 16ffc16f 85991a4d (b4660f17)
[14773.959259] ---[ end trace 0000000000000000 ]---
[14773.963892] Kernel panic - not syncing: Fatal exception in interrupt
[14773.970268] ---[ end Kernel panic - not syncing: Fatal exception in interrupt ]---
```

The original captured diagnostic output remains preserved in the local investigation archive.

This excerpt is sufficient to identify the principal failure characteristics without publishing the complete raw diagnostic dataset.

## Interpretation of the kernel paging fault

### Faulting virtual address

The kernel reported:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8
```

This indicates that the kernel encountered a memory access or instruction-fetch condition that could not be handled normally.

The reported virtual address was:

```text
0xc0fe9ab8
```

This is a virtual memory address, not a directly identified physical RAM location.

The address alone does not establish that a particular physical memory component is defective.

Possible explanations for an invalid kernel memory access include:

- An invalid or corrupted pointer.
- Corrupted kernel memory.
- Incorrect memory translation state.
- A kernel or driver implementation defect.
- Hardware operating instability.
- An interaction between multiple software and hardware components.

The captured report does not independently distinguish between these possibilities.

### Page directory diagnostic

The kernel additionally reported:

```text
[c0fe9ab8] *pgd=00e0041e(bad)
```

The `pgd` diagnostic refers to the page global directory used by the kernel's virtual memory translation mechanisms.

The kernel identified the displayed entry as invalid or otherwise unacceptable in the context of the fault.

This is evidence of a failed memory translation condition.

It does not establish how the invalid state originated.

In particular, it does not independently prove defective RAM, a damaged processor, or a specific wireless driver bug.

The value could reflect corruption that occurred before the kernel attempted to use the affected address.

### ARM internal error

The reported internal error was:

```text
Internal error: Oops: 8000000d [#1] ARM
```

An Oops is a Linux kernel diagnostic report generated when the kernel encounters a serious unexpected condition.

An Oops does not necessarily terminate the entire operating system in every situation.

In this case, however, the report progressed to an explicit fatal kernel panic.

The `[#1]` marker identifies this as the first numbered Oops in the reported sequence.

The exact architecture-specific fault status has not been independently decoded against the matching ARM kernel source and processor fault-status definitions.

The hexadecimal error value is therefore retained as part of the observed failure signature rather than assigned an unsupported detailed interpretation.

## Processor execution context

The captured report identified:

```text
CPU: 0 PID: 59 Comm: kworker/u3:0
```

The Raspberry Pi Zero W uses a single-core BCM2835 processor.

The reported task was a Linux kernel worker rather than the Python HTTPS stress-test process.

Kernel worker threads execute deferred kernel work, including operations scheduled by device drivers.

This is consistent with the failure occurring within kernel-managed activity rather than being an ordinary Python exception.

However, the reported current task does not necessarily identify the precise instruction responsible for the original corruption.

A fatal exception may occur while unrelated or previously scheduled kernel activity is executing.

## Broadcom wireless SDIO workqueue

The most relevant execution-context information was:

```text
Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]
```

This line identifies the active workqueue and its associated function.

| Identifier | Meaning |
|---|---|
| `brcmfmac` | Broadcom FullMAC wireless kernel driver |
| `brcmf_wq` | Wireless driver workqueue |
| `mmc1:0001:1` | SDIO device identification |
| `brcmf_sdio_dataworker` | Wireless driver's SDIO data-processing worker |

The Raspberry Pi Zero W communicates with its integrated wireless chipset through an SDIO interface.

The `brcmfmac` driver participates in communication between the Linux networking subsystem and the wireless device firmware.

The reported workqueue context is therefore directly relevant to the network workload being performed at the time of the failure.

### Simplified wireless data path

```mermaid
flowchart TD
    APP["Python HTTPS application"]
    TLS["TLS implementation"]
    TCP["Linux TCP/IP networking stack"]
    DRIVER["brcmfmac wireless driver"]
    SDIO["SDIO transport"]
    WIFI["Broadcom wireless chipset"]
    LAN["Local wireless network"]

    APP <--> TLS
    TLS <--> TCP
    TCP <--> DRIVER
    DRIVER <--> SDIO
    SDIO <--> WIFI
    WIFI <--> LAN
```

This diagram illustrates the conceptual data path.

It is not a reconstructed kernel call stack.

The captured report places the failure in the context of wireless SDIO processing, but the precise faulting instruction and complete causal path remain unresolved.

### SDIO is not equivalent to SD card storage

The SDIO device identifier contains an MMC subsystem reference.

This must not be interpreted as direct evidence of a microSD storage failure.

Linux uses related MMC subsystem infrastructure for both storage devices and SDIO-connected peripherals.

In this report, the workqueue name and associated driver function identify the wireless SDIO context.

No direct microSD read or write failure was established as the cause of the captured kernel panic.

## Program counter and link register

The kernel reported:

```text
PC is at 0xc0fe9ab8
LR is at 0xc2f22844
```

The program counter, or PC, identifies the processor's reported instruction execution location.

The link register, or LR, commonly contains return-address information on ARM processors, although its precise meaning depends on the execution context.

The reported PC matches the virtual address identified in the paging fault.

This makes an invalid instruction-fetch or control-flow condition a relevant possibility.

However, the available excerpt is insufficient to reconstruct the exact processor exception state or establish the original source of the invalid address.

The reported addresses were not resolved against matching kernel symbols.

A complete instruction-level analysis would require additional evidence, potentially including:

- The exact matching uncompressed kernel image.
- Matching kernel symbol information.
- Matching wireless kernel module binaries.
- Module load addresses from the affected boot.
- Complete processor register state.
- Complete available stack and exception information.
- The corresponding kernel source and build configuration.

These artifacts were not collected as part of the completed investigation.

Consequently, no exact source-code line or specific invalid pointer operation has been identified.

## Kernel instruction diagnostic

The kernel report included:

```text
Code: 248d9b8b 1a26b89f 16ffc16f 85991a4d (b4660f17)
```

This diagnostic displays instruction-sized values associated with the reported execution location.

The values are preserved as part of the original failure signature.

They have not been independently disassembled or validated against the matching kernel binary.

Without establishing that the reported address refers to valid executable code, interpreting these values as an ordinary sequence of kernel instructions could be misleading.

The report therefore does not assign a specific instruction-level cause based on this line.

## Kernel taint information

The kernel report contained:

```text
Tainted: G         C
```

Linux kernel taint flags provide information about conditions that may affect kernel debugging and support.

The `G` marker indicates that the proprietary-module taint flag was not set.

The `C` marker indicates that a staging driver had been loaded.

The presence of a staging driver does not independently establish that it caused the failure.

Kernel taint information is useful contextual evidence, but it is not a root-cause diagnosis.

The captured report does not establish a causal relationship between the staging-driver taint and the wireless SDIO failure context.

## Fatal exception in interrupt

The final kernel failure was explicitly reported as:

```text
Kernel panic - not syncing: Fatal exception in interrupt
```

This is the strongest direct evidence obtained during the investigation.

The kernel encountered a fatal exception in a context from which it could not safely continue normal operation.

The failure was not merely:

- An unsuccessful HTTPS request.
- An HTTP response error.
- A Python exception.
- A terminated dashboard subprocess.
- An ordinary SSH disconnection.
- A temporary DNS failure.
- An isolated loss of UDP diagnostic messages.

The operating system had entered a fatal kernel panic state.

The independent UART receiver preserved the panic message even though network-based diagnostics had stopped.

The exact relationship between the reported worker thread, interrupt context, and the original invalid memory access was not reconstructed.

## Cross-channel event correlation

The application-stage logger and both heartbeat senders recorded monotonic timestamps.

The kernel report also contained timestamps originating from the same system boot.

This allowed the final events to be compared without relying exclusively on wall-clock timestamps from different devices.

### Final monotonic timestamps

| Event | Monotonic timestamp |
|---|---:|
| Final UDP heartbeat | 14772.828 |
| Final UART heartbeat | 14772.872 |
| HTTPS request 333 started | 14773.311 |
| Beginning of kernel fault report | 14773.639421 |
| Paging fault message | 14773.642542 |
| Internal error message | 14773.653834 |
| Wireless workqueue diagnostic | 14773.727868 |
| Fatal kernel panic message | 14773.963892 |
| Final panic report line | 14773.970268 |

### Relative event timing

Using the start of HTTPS request 333 as the reference point:

| Event | Relative time |
|---|---:|
| Final UDP heartbeat | -483 ms |
| Final UART heartbeat | -439 ms |
| HTTPS request started | 0 ms |
| Beginning of kernel fault report | +328 ms |
| Paging fault message | +332 ms |
| Internal error message | +343 ms |
| Wireless workqueue diagnostic | +417 ms |
| Fatal kernel panic message | +653 ms |
| Final panic report line | +659 ms |

The values are rounded to the nearest millisecond.

The original application and heartbeat monotonic timestamps were recorded with millisecond precision.

The kernel timestamps contain additional decimal precision, but this does not establish equivalent precision across every diagnostic source.

### Event sequence diagram

```mermaid
sequenceDiagram
    participant H as Independent heartbeats
    participant A as HTTPS stress application
    participant K as Linux kernel
    participant R as Raspberry Pi 4 collector

    H->>R: Final UDP heartbeat
    H->>R: Final UART heartbeat
    A->>R: HTTP_START seq=333
    Note over A,K: HTTPS request in progress
    K->>R: UART paging fault report
    K->>R: brcmfmac SDIO workqueue context
    K->>R: Fatal exception in interrupt
    Note over H,K: System activity stops
    Note over R: Diagnostic evidence preserved
```

The kernel fault report began approximately 328 milliseconds after the application recorded the start of request 333.

The fatal panic message appeared approximately 653 milliseconds after the request start.

The final captured panic report line appeared approximately 659 milliseconds after the request start.

These intervals establish a close temporal relationship between the HTTPS workload and the kernel failure.

They do not independently prove that the HTTPS request directly caused the original memory corruption.

## System health immediately before failure

The final received UDP heartbeat contained the following measurements.

| Metric | Recorded value |
|---|---:|
| CPU utilization | 2.97% |
| I/O wait | 0.00% |
| One-minute load average | 0.01 |
| Available memory | 386,692 KiB |
| Available memory | Approximately 377.6 MiB |
| CPU temperature | 38.5 °C |
| Running processes | 1 |
| Blocked processes | 0 |
| Scheduling delay | Approximately 1.14 ms |
| Receive errors | 0 |
| Receive dropped packets | 0 |
| Transmit errors | 0 |
| Transmit dropped packets | 0 |

The final heartbeat was generated approximately 483 milliseconds before the HTTPS request began.

It preceded the beginning of the captured kernel fault report by approximately 811 milliseconds.

### CPU utilization

The final sampled CPU utilization was low.

The system was not exhibiting sustained CPU saturation immediately before the recorded failure.

This does not exclude short activity spikes between heartbeat samples.

### Memory availability

Approximately 377.6 MiB of memory remained available.

No obvious system-wide memory exhaustion was observed.

Available memory is not a memory-integrity test.

A kernel memory corruption condition can occur even when substantial unused memory remains available.

### Temperature

The most recently sampled CPU temperature was 38.5 °C.

This was consistent with the operating temperatures observed during the preceding baseline monitoring period.

There was no evidence of excessive CPU temperature in the available measurements.

The temperature sensor was sampled approximately every ten seconds, so the final heartbeat does not provide an instantaneous measurement at the exact moment of the fault.

### Wireless interface statistics

The monitored wireless interface error and dropped-packet counters remained at zero.

These counters do not expose every possible driver, firmware, or SDIO failure.

Their normal values therefore do not contradict the subsequent kernel panic.

### Overall interpretation

The final system health measurements did not identify:

- Progressive memory exhaustion.
- Sustained CPU saturation.
- Sustained I/O blocking.
- Excessive CPU temperature.
- Increasing wireless interface error counters.

The failure occurred despite apparently normal sampled operating conditions.

This supports investigation of faults that are not necessarily preceded by gradual resource exhaustion.

## Network packet capture correlation

The Raspberry Pi 4 simultaneously recorded targeted HTTPS network traffic.

The final connection associated with the failure showed:

1. Successful TCP connection establishment.
2. Client data consistent with the beginning of TLS negotiation.
3. Server acknowledgement of the client data.
4. Transmission of server-side data consistent with the TLS handshake.
5. No subsequent client acknowledgements.
6. Repeated server retransmissions.

The server-side Nginx and uWSGI logs did not contain a completed HTTP request corresponding to stress-test request 333.

The last recorded successful sensor request was request 332.

The available evidence therefore places the failure during the apparent TLS handshake, before the next completed HTTP request was recorded by the server.

This is consistent with the application-stage logger reporting `DHT22_STRESS_HTTP_START` without a subsequent completion event.

However, the packet capture was collected on the server side.

It cannot independently establish whether a specific transmitted packet reached the Zero W or whether that packet triggered the kernel exception.

The HTTPS payload was not decrypted.

TLS message interpretations are based on the observed connection sequence and payload characteristics.

See [Packet capture analysis](packet-capture-analysis.md) for the detailed packet-level observations.

## Relationship to earlier system freezes

Before the captured kernel panic, the Raspberry Pi Zero W had experienced failures during several application workloads.

| Workload | Observed time before failure | Final available evidence |
|---|---:|---|
| Normal e-paper dashboard | Approximately 20 h | Complete system unresponsiveness |
| Preview-only test 1 | Approximately 1 h 57 min | DHT22 fetch started |
| Preview-only test 2 | Approximately 25 h 5 min | DHT22 HTTPS request started |
| Isolated HTTPS stress test A | Approximately 2 h 53 min | Captured fatal kernel panic |

The earlier failures exhibited similar external symptoms.

The progressive isolation experiments removed physical display updates and other dashboard operations while retaining the ability to reproduce a severe system failure.

The captured kernel panic provides a plausible explanation for the earlier freezes.

However, the earlier failures were not captured through the independent UART console.

It cannot be conclusively established that every earlier freeze involved the same kernel fault.

## Related upstream issue

### Raspberry Pi Linux issue #5572

A particularly relevant upstream report was identified in the Raspberry Pi Linux kernel repository:

[Raspberry Pi Zero W: kernel oops and panic under memory or storage load in any recent kernel — Issue #5572](https://github.com/raspberrypi/linux/issues/5572)

The issue was opened on 2023-08-13.

The original reporter experienced recurring kernel failures on Raspberry Pi Zero W devices, particularly during memory-intensive and storage-intensive workloads.

The reported Raspberry Pi OS installation used the same kernel build as the device investigated in this project:

```text
6.1.21+ #1642
```

The reporter also described improved stability with an older kernel.

A Raspberry Pi contributor, `pelwell`, suggested evaluating a small core voltage increase:

```ini
over_voltage=2
```

The contributor discussed variation in the operating requirements of individual chips.

The original reporter subsequently reported that a higher-capacity external power supply had not resolved the failures, whereas the voltage adjustment allowed the previously failing stress tests to complete successfully.

A Raspberry Pi collaborator, `popcornmix`, explained that a small fraction of boards could exhibit reliability problems at their default voltage despite passing manufacturing tests.

The issue was closed after the workaround was reported as successful.

Additional users subsequently reported similar improvements.

### Relevance to this investigation

The upstream issue is relevant because it describes:

- The same Raspberry Pi hardware family.
- The same Linux kernel build.
- Recurring kernel-level failures under particular workloads.
- A voltage-related mitigation hypothesis.
- Reported improvement following the same configuration adjustment.

The upstream workload was not identical to the isolated HTTPS workload used in this project.

The issue therefore provides supporting evidence for a mitigation experiment rather than proof of an identical root cause.

The contributor's explanation of manufacturing variation also does not establish the prevalence or cause of instability on the particular board investigated here.

## Related community report

During the original investigation, a Raspberry Pi community discussion was identified:

[Raspberry Pi Forums — Zero W Unable to Boot](https://forums.raspberrypi.com/viewtopic.php?p=2356634)

The discussion was noted because it appeared to contain a closely matching kernel fault signature, including the same kernel build and wireless SDIO execution context.

The discussion reportedly referenced another user's kernel failure report and a voltage-related workaround.

The original underlying report has not been independently verified for this documentation.

The forum page could not be reopened during the final documentation review.

Consequently, this reference is retained as a historical research lead rather than treated as independently verified primary evidence.

The mitigation hypothesis is independently supported by Raspberry Pi Linux issue #5572.

## Root-cause hypotheses

The investigation considered several possible underlying causes.

### Hypothesis 1 — Dashboard application defect

The initial failures occurred during normal dashboard operation.

This made an application defect a reasonable initial hypothesis.

However, the isolated HTTPS workload reproduced a fatal kernel panic without executing the complete dashboard application.

An ordinary dashboard-level exception is therefore insufficient to explain the captured failure.

The dashboard workload may still expose an underlying operating system or hardware problem.

### Hypothesis 2 — E-paper driver or SPI communication

The timing of the initial failures made display refresh operations a reasonable area of investigation.

A timeout was added to the display driver's busy-wait handling.

Subsequent preview-only tests reproduced the failure without physical display initialization or updates.

The isolated HTTPS workload also reproduced the failure without active display communication.

These observations substantially reduce the likelihood that active SPI display operations were required to trigger the captured failure.

They do not exclude every possible electrical effect of the connected display hardware.

### Hypothesis 3 — Wireless driver or firmware defect

The captured kernel report identified the `brcmfmac` SDIO data worker.

The failure also occurred during an active HTTPS request.

A defect or unexpected condition within the wireless driver, wireless firmware, SDIO transport, or associated kernel networking path remains a plausible hypothesis.

However, the workqueue context does not independently establish that the wireless driver originated the invalid memory state.

No kernel patch, firmware replacement, or driver-level fix was tested during the completed comparative experiment.

### Hypothesis 4 — Insufficient SoC operating voltage margin

Related upstream reports described Raspberry Pi Zero W instability that improved following a small core voltage increase.

The investigated device subsequently exhibited substantially improved observed stability after applying the same configuration adjustment.

This supports the hypothesis that insufficient operating voltage margin may have contributed to the failure.

However, no direct electrical characterization of the processor was performed.

The precise internal component or timing condition affected by the voltage adjustment remains unknown.

### Hypothesis 5 — External power supply instability

The original external power supply and cable were retained during both comparative stress tests.

The device exhibited improved observed stability after changing the internal core voltage configuration.

This makes the internal operating voltage hypothesis particularly relevant.

Nevertheless, the external supply was not independently characterized using an oscilloscope or equivalent measurement equipment.

Transient voltage drops, cable resistance, and other supply-related effects cannot be conclusively excluded.

### Hypothesis 6 — Physical memory or storage defect

The captured report contains an invalid page directory diagnostic and a kernel paging fault.

Memory corruption is therefore relevant to the investigation.

However, the captured fault does not establish a physical RAM defect.

No dedicated destructive memory test or controlled storage stress comparison was performed as part of the completed investigation.

No direct microSD I/O failure was identified in the available evidence.

Physical memory and storage faults remain unverified possibilities rather than established causes.

### Hypothesis 7 — Excessive operating temperature

The final recorded CPU temperature before the kernel panic was 38.5 °C.

The preceding baseline test recorded a maximum temperature of 40.6 °C.

The available temperature measurements do not support excessive CPU temperature as the primary explanation for the captured failure.

Ambient temperature and short-duration internal thermal conditions were not independently measured.

The final enclosure's thermal behavior also remains unverified.

## Evidence assessment

| Hypothesis | Assessment based on available evidence |
|---|---|
| Ordinary application exception | Insufficient to explain the captured kernel panic |
| Active e-paper or SPI communication required | Not supported by the isolation experiments |
| Wireless driver or SDIO involvement | Supported as the observed execution context |
| Specific wireless driver defect | Plausible but unconfirmed |
| Insufficient internal voltage margin | Supported mitigation hypothesis |
| External power supply instability | Not conclusively excluded |
| Physical RAM defect | Unconfirmed |
| MicroSD storage defect | Unconfirmed |
| Excessive CPU temperature | Not supported by recorded temperatures |
| System-wide memory exhaustion | Not supported by recorded memory availability |

These assessments are based on the completed investigation.

They are not numerical probabilities or definitive component-level diagnoses.

## Controlled mitigation experiment

Following the captured kernel panic and upstream issue review, the original boot configuration was backed up.

The following setting was added:

```ini
over_voltage=2
```

The Raspberry Pi Zero W was rebooted.

The reported core voltage changed from:

```text
1.3500 V
```

to:

```text
1.4000 V
```

The reported increase was 50 mV.

No intentional CPU frequency increase was applied.

The original hardware, operating system, kernel, wireless firmware, external power supply, and isolated HTTPS workload were retained.

The planned test duration and remote event-log capacity were increased to support the extended experiment.

The device was then subjected to the same repeated HTTPS request workload.

## Comparative outcome

| Metric | Original voltage | Increased voltage |
|---|---:|---:|
| Reported core voltage | 1.3500 V | 1.4000 V |
| Observed test duration | 2 h 53 min | 41 h 25 min |
| Completed requests | 332 | 4,770 |
| Successful requests | 332 | 4,767 |
| Handled request failures | 0 | 3 |
| Observed kernel panics | 1 | 0 |
| Test termination | Fatal kernel panic | Manual stop |

The second stress test remained operational for approximately 14.36 times the observed duration of the first test.

Three ordinary HTTPS request failures occurred during the second test.

The application handled these failures and continued operating.

No kernel panic or unexpected reboot was observed during the completed test interval.

The second test was manually stopped before its planned 72-hour duration.

Its eventual failure time, if any, remains unknown.

See [HTTPS stress testing](https-stress-test.md) for the complete comparative results.

## Interpretation of the voltage adjustment

The improved observed stability following the voltage adjustment is consistent with the hypothesis of insufficient SoC operating margin.

However, the result does not independently establish:

- A specific processor manufacturing defect.
- A defective physical memory component.
- A specific wireless firmware defect.
- A particular kernel source-code defect.
- The exact mechanism through which the voltage adjustment affected stability.
- Permanent elimination of the original failure.

The voltage adjustment may mitigate an underlying hardware or software interaction without identifying its original cause.

A successful workaround and a definitive root-cause diagnosis are different outcomes.

Only one extended comparative test was performed at each voltage configuration.

A controlled reversal to the original voltage configuration was not performed.

The device was also rebooted between tests.

Other environmental conditions were not independently controlled.

The evidence supports retaining the voltage adjustment as a promising device-specific mitigation while continuing normal operational monitoring.

## Potential deeper investigation

If further failures occur, additional investigation could include:

- Resolving captured kernel addresses against matching kernel symbols.
- Examining the corresponding ARM exception-handling implementation.
- Reviewing the matching `brcmfmac` SDIO driver source.
- Comparing behavior with another supported kernel version.
- Comparing wireless firmware versions.
- Evaluating wireless power-saving behavior.
- Measuring external supply-voltage transients.
- Performing controlled memory and storage integrity tests.
- Comparing behavior with another Raspberry Pi Zero W.
- Comparing behavior with the available Raspberry Pi Zero 2 W.
- Evaluating a controlled reversal of the voltage adjustment.

These are potential future experiments.

They were not performed as part of the completed comparative investigation.

Changing multiple variables simultaneously would reduce the ability to attribute any observed stability change to a particular intervention.

Further testing should therefore preserve the existing evidence and introduce individual changes where practical.

## Evidence preservation

The captured kernel panic and associated diagnostic evidence were archived before recovering the failed device.

The archive is stored on the independent Raspberry Pi 4 collector:

```text
~/zero-diagnostics/archive/kernel-panic-20261203/
```

The archive contains approximately 82 MiB of diagnostic data, including:

- Application-stage event logs.
- UDP system heartbeat logs.
- UART heartbeat messages.
- Captured kernel console output.
- Targeted HTTPS packet captures.

The original raw diagnostic files are retained locally.

Only selected and reviewed excerpts are included in the public repository.

A separate SHA-256 checksum manifest was not generated for this initial failure archive at the time of creation.

Checksum generation and verification were subsequently introduced for the extended comparative stress-test archive.

## Investigation limitations

The completed kernel panic analysis has several limitations:

- Only one failure was captured through the independent UART console.
- Earlier system freezes cannot be conclusively assigned the same failure signature.
- Kernel addresses were not resolved against matching symbol information.
- The exact faulting instruction was not reconstructed.
- The architecture-specific error status was not fully decoded.
- The original source of the invalid memory state remains unknown.
- The active wireless workqueue does not prove a specific wireless driver defect.
- Server-side packet capture does not prove reception of individual packets by the Zero W.
- External supply-voltage transients were not independently measured.
- Physical memory integrity was not independently established.
- No controlled kernel or firmware version comparison was performed.
- No controlled reversal of the voltage adjustment was performed.
- The comparative stress test ended before its planned 72-hour duration.
- The related community report could not be independently reopened during documentation review.
- Long-term stability during normal dashboard operation remains under observation.

These limitations restrict the root-cause conclusions but do not invalidate the directly captured fatal kernel panic.

## Lessons learned

### Preserve evidence outside the failing system

A system that becomes completely unresponsive may not preserve its final local diagnostic output.

Independent evidence collection substantially improves the ability to investigate fatal failures.

### Use diagnostic channels with different dependencies

Application-stage logging and UDP heartbeat monitoring were valuable but shared a dependency on wireless networking.

The independent UART connection provided the missing kernel-level evidence.

### Separate the triggering workload from the underlying fault

The HTTPS workload reproduced the failure.

This does not mean that HTTPS, Python Requests, or the DHT22 endpoint was inherently defective.

A normal workload can expose an underlying kernel, firmware, or hardware stability problem.

### Search existing issue reports early

Related upstream issue reports can provide valuable diagnostic hypotheses before extensive custom instrumentation is developed.

Vendor repositories, kernel issue trackers, and relevant technical community discussions should be examined early when investigating recurring driver, firmware, or hardware failures.

Matching symptoms should still be verified through independent evidence and controlled experiments.

### Avoid overstating successful mitigations

A longer successful observation period is useful evidence of improved stability.

It is not automatically proof of a permanent fix or a definitive root cause.

The distinction between an observed failure, a suspected cause, and a successful mitigation should remain explicit.

## Conclusion

The independent UART diagnostic infrastructure successfully captured a fatal Linux kernel panic on the original Raspberry Pi Zero W.

The failure occurred during an isolated HTTPS workload and was reported in the context of the Broadcom wireless driver's SDIO data-processing workqueue.

The final system health measurements showed no obvious resource exhaustion or excessive operating temperature.

Server-side packet capture correlated the failure with an incomplete HTTPS connection.

Related upstream reports provided a voltage-related mitigation hypothesis.

Following a reported 50 mV core voltage increase, the same device remained operational for more than 41 hours under the previously failing workload.

The original Raspberry Pi Zero W was subsequently returned to normal weather dashboard operation.

The kernel panic is confirmed.

The improved observed stability following the voltage adjustment is documented.

The precise underlying cause of the kernel memory access failure remains unresolved.

## References

- [Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)
- [Raspberry Pi Forums — Zero W Unable to Boot](https://forums.raspberrypi.com/viewtopic.php?p=2356634)
- [Raspberry Pi configuration documentation](https://www.raspberrypi.com/documentation/computers/config_txt.html)
- [Raspberry Pi Linux kernel repository](https://github.com/raspberrypi/linux)
- [Linux kernel documentation — Tainted kernels](https://docs.kernel.org/admin-guide/tainted-kernels.html)

## Related documentation

- [Investigation timeline](investigation-timeline.md)
- [Diagnostic architecture](diagnostic-architecture.md)
- [Hardware setup](hardware-setup.md)
- [Baseline stability test](baseline-test.md)
- [HTTPS stress testing](https-stress-test.md)
- [Packet capture analysis](packet-capture-analysis.md)
- [Resolution and mitigation](resolution.md)

---

[Back to investigation overview](README.md)
