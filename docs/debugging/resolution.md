# Resolution and Mitigation

[Back to investigation overview](README.md)

## Overview

This document summarizes the outcome of the Raspberry Pi Zero W stability investigation, the implemented mitigation, the comparative test results, and the return to normal weather dashboard operation.

The investigation successfully reproduced a fatal Linux kernel panic using an isolated HTTPS workload.

Independent UART diagnostics captured the kernel fault, while application-stage logging, system heartbeats, and network packet capture provided additional context.

Related Raspberry Pi kernel issue reports motivated a small core voltage adjustment.

Following this adjustment, the original Raspberry Pi Zero W remained operational for more than 41 hours under the previously failing workload.

The device was subsequently returned to normal weather dashboard operation.

The implemented adjustment is considered a promising device-specific mitigation.

The precise underlying cause of the kernel memory access failure has not been conclusively established.

## Resolution status

| Investigation objective | Status |
|---|---|
| Reproduce the original failure condition | Completed |
| Isolate the relevant application workload | Completed |
| Establish independent remote monitoring | Completed |
| Capture kernel-level failure evidence | Completed |
| Correlate the failure with network activity | Completed |
| Identify a relevant upstream mitigation | Completed |
| Evaluate the mitigation experimentally | Completed |
| Restore physical e-paper operation | Completed |
| Preserve diagnostic evidence | Completed |
| Resume original dashboard development | Completed |
| Establish long-term production stability | Ongoing |
| Establish the definitive underlying root cause | Unresolved |

The distinction between mitigation and root-cause resolution is intentional.

A successful mitigation can restore practical usability without fully explaining the underlying failure mechanism.

## Original investigation objectives

The original objective was to operate a Raspberry Pi Zero W as a compact, low-power weather dashboard using a Waveshare 4.2-inch e-paper display.

Recurring system freezes prevented reliable unattended operation.

The investigation therefore focused on restoring reliable operation while retaining the original hardware whenever practical.

Replacing the Raspberry Pi Zero W with a newer model was considered an alternative rather than the preferred initial resolution.

The original development objectives remained:

- Display local weather measurements.
- Display system health information.
- Operate continuously with low resource consumption.
- Refresh the physical e-paper display periodically.
- Recover gracefully from ordinary sensor and network errors.
- Support automatic startup through systemd.
- Maintain a reproducible development and deployment workflow.

The stability investigation temporarily interrupted normal feature development.

Following the comparative stress tests, development of the original dashboard was resumed.

## Summary of the diagnostic progression

The investigation progressed through several increasingly focused stages.

| Stage | Principal outcome |
|---|---|
| Normal dashboard operation | Recurring complete system freezes |
| Display driver inspection | Busy-wait timeout added |
| Preview-only execution | Failure reproduced without physical display updates |
| Detailed application instrumentation | Failure window narrowed to DHT22 HTTPS activity |
| Independent UDP monitoring | Stable background operation established |
| Independent UART monitoring | Kernel console evidence became available |
| Targeted packet capture | Final HTTPS connection characterized |
| Isolated HTTPS stress test A | Fatal kernel panic reproduced |
| Upstream issue investigation | Voltage-related mitigation hypothesis identified |
| Isolated HTTPS stress test B | Extended operation without an observed kernel panic |
| Production restart | Physical dashboard operation restored |

The detailed chronological progression is documented in [Investigation timeline](investigation-timeline.md).

## Confirmed failure classification

The independent UART diagnostic channel captured the following kernel failure signature:

```text
Unable to handle kernel paging request at virtual address c0fe9ab8

Internal error: Oops: 8000000d [#1] ARM

Workqueue: brcmf_wq/mmc1:0001:1 brcmf_sdio_dataworker [brcmfmac]

Kernel panic - not syncing: Fatal exception in interrupt
```

This established that the reproduced system failure was a fatal Linux kernel panic.

The active execution context involved the Broadcom wireless driver's SDIO data-processing workqueue.

The failure occurred during an isolated HTTPS request.

Neither active e-paper display communication nor complete dashboard execution was required to reproduce the captured failure.

The available evidence does not conclusively establish whether the original invalid memory state originated from:

- A kernel implementation defect.
- A wireless driver defect.
- Wireless firmware behavior.
- SDIO communication instability.
- Insufficient SoC operating voltage margin.
- Physical memory corruption.
- Another hardware or software interaction.

The detailed kernel analysis is available in [Kernel panic analysis](kernel-panic-analysis.md).

## Upstream mitigation hypothesis

Following the captured kernel panic, existing Raspberry Pi issue reports were investigated.

A particularly relevant report was identified:

[Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)

The issue describes Raspberry Pi Zero W kernel failures under memory or storage workloads.

The reported hardware family and kernel build were relevant to the investigated device.

Raspberry Pi contributors discussed variation in the operating voltage requirements of individual chips and suggested evaluating:

```ini
over_voltage=2
```

The original reporter subsequently reported improved stability following this adjustment.

This provided a practical and testable mitigation hypothesis.

The upstream report did not establish that the investigated device necessarily suffered from an identical underlying fault.

The mitigation was therefore evaluated through a comparative experiment rather than applied as an assumed definitive repair.

## Mitigation selection

The selected intervention was a small increase in the configured SoC core voltage.

The original Raspberry Pi Zero W was retained.

No intentional changes were made to:

- CPU clock frequency.
- GPU clock frequency.
- SDRAM clock frequency.
- Linux kernel version.
- Wireless firmware.
- Wireless power-saving configuration.
- External power supply.
- USB power cable.
- microSD card.
- Physical display connection.
- HTTPS client implementation.
- HTTPS endpoint.
- Request timeout configuration.
- Request interval.

The planned stress-test duration and remote event-log retention capacity were increased separately to support the longer observation period.

The device was rebooted to apply the voltage configuration.

The reboot and uncontrolled environmental conditions must also be considered when interpreting the experimental results.

## Original operating configuration

Before applying the mitigation, the existing operating configuration was inspected.

The reported values included:

| Parameter | Original value |
|---|---:|
| Reported core voltage | 1.3500 V |
| Configured ARM frequency | 1000 MHz |
| Configured minimum ARM frequency | 700 MHz |
| Configured core frequency | 400 MHz |
| Configured GPU frequency | 300 MHz |
| Configured SDRAM frequency | 450 MHz |
| Observed ARM clock | Approximately 1 GHz |
| Reported throttling status | `0x0` |

The original boot configuration did not contain the subsequently introduced `over_voltage=2` setting.

These values describe the investigated device and firmware configuration.

They must not be interpreted as universal operating values for every Raspberry Pi Zero W.

The reported voltage and clock values were obtained through the Raspberry Pi firmware diagnostic interface.

They are not independent electrical measurements.

## Configuration backup

Before modifying the boot configuration, the original file was backed up.

The investigated Raspberry Pi OS Bullseye installation uses:

```text
/boot/config.txt
```

The backup was created on 2026-12-03 using:

```bash
sudo cp -a /boot/config.txt \
    /boot/config.txt.before-over-voltage-20261203
```

The resulting backup file is:

```text
/boot/config.txt.before-over-voltage-20261203
```

The original backup was retained after the mitigation was applied.

It provides a reference for the previous boot configuration and a possible recovery path.

Existing configuration backups should not be overwritten when repeating this procedure.

On newer Raspberry Pi OS installations, the active boot configuration may instead be located under `/boot/firmware/`.

The correct configuration path must be established before making changes.

## Applied configuration adjustment

The following configuration block was appended to the existing boot configuration:

```ini
[all]
# BCM2835 stability test - 2026-12-03
# Reference: https://github.com/raspberrypi/linux/issues/5572
over_voltage=2
```

The `[all]` section ensures that the following configuration applies outside any preceding model-specific conditional section.

The comment records the purpose, date, and supporting upstream issue reference.

No existing configuration settings were intentionally removed or replaced.

The modified file was compared with the original backup:

```bash
sudo diff -u \
    /boot/config.txt.before-over-voltage-20261203 \
    /boot/config.txt
```

The comparison confirmed that the intended configuration block was the only modification.

A nonzero exit status from `diff` is expected when differences are present.

The output must be inspected to verify that no unintended changes have been introduced.

## Applying the configuration

The voltage configuration requires a reboot before it takes effect.

The device was rebooted after the configuration change:

```bash
sudo reboot
```

After the reboot, the operating configuration and diagnostic services were inspected.

The relevant verification commands included:

```bash
vcgencmd measure_volts core
vcgencmd measure_clock arm
vcgencmd measure_temp
vcgencmd get_throttled
```

The boot configuration was also inspected:

```bash
grep -n 'over_voltage' /boot/config.txt
```

The existing diagnostic services were verified before starting the comparative stress test.

## Verified operating values

The reported core voltage changed from:

```text
volt=1.3500V
```

to:

```text
volt=1.4000V
```

The observed difference was:

```text
1.4000 V - 1.3500 V = 0.0500 V
```

This corresponds to a reported increase of 50 mV.

| Measurement | Before adjustment | After adjustment |
|---|---:|---:|
| Reported core voltage | 1.3500 V | 1.4000 V |
| Observed ARM clock | Approximately 1 GHz | Approximately 1 GHz |
| Reported throttling status | `0x0` | `0x0` |

The observed ARM clock measurements were approximately:

```text
Before: 1000106000 Hz
After:  1000104000 Hz
```

The small difference between these reported clock measurements does not represent an intentional frequency configuration change.

No CPU overclocking was introduced as part of the mitigation.

## Electrical interpretation

The `over_voltage` setting concerns the internal operating voltage configuration of the SoC.

It does not increase the nominal external USB supply voltage.

The external power supply remained the original Samsung EP-TA200 adapter operating at its normal 5 V USB output.

The voltage adjustment is consistent with the hypothesis that additional operating voltage margin may improve stability on an affected device.

However, the exact electrical mechanism has not been established.

The reported core voltage does not independently characterize:

- Instantaneous internal voltage fluctuations.
- External USB supply transients.
- Voltage regulator behavior under every workload.
- Individual transistor timing margins.
- Memory subsystem electrical integrity.
- Long-term component degradation.

No oscilloscope measurements or component-level electrical characterization were performed.

The firmware-reported `get_throttled` value remained `0x0` during the inspected operating conditions.

This must not be treated as proof that the external power supply was free from transient voltage problems.

In particular, the original Raspberry Pi Zero W does not provide the same low-voltage detection capabilities as some later Raspberry Pi models.

## Voltage adjustment precautions

The applied setting was selected for a specific device exhibiting reproducible kernel-level instability.

It is not a general recommendation to increase the voltage of normally functioning Raspberry Pi devices.

Increasing operating voltage may affect:

- Electrical power consumption.
- Heat generation.
- Long-term component reliability.
- Operating margins of the affected hardware.

The observed temperature measurements do not establish that the adjustment has no long-term electrical consequences.

A voltage-related mitigation should be evaluated conservatively.

The smallest effective adjustment is generally preferable to unnecessarily large voltage increases.

No larger voltage setting was evaluated during this investigation.

No intentional CPU frequency increase was introduced.

The long-term electrical effects of the applied setting were not measured.

## Comparative stress-test configuration

The original isolated HTTPS workload was retained for the second extended test.

The test service configuration was adjusted to allow a longer observation period.

| Parameter | Test A | Test B |
|---|---:|---:|
| Request delay | 30 s | 30 s |
| Connection timeout | 5 s | 5 s |
| Read timeout | 12 s | 12 s |
| Planned application duration | 24 h | 72 h |
| systemd runtime limit | 25 h | 73 h |
| Automatic restart | Disabled | Disabled |
| Core voltage configuration | Original default | `over_voltage=2` |

The previous stress-test service configuration was backed up before changing its runtime limits.

The remote UDP application-event receiver was also updated to increase its rotating log capacity.

The log rotation threshold was increased from 1 MiB to 10 MiB per file.

The number of retained backup files remained unchanged.

This collector-side change was introduced in commit:

```text
7fee09e
```

The isolated HTTPS request implementation remained unchanged.

See [HTTPS stress testing](https-stress-test.md) for the complete experimental configuration.

## Comparative results

| Metric | Test A | Test B |
|---|---:|---:|
| Reported core voltage | 1.3500 V | 1.4000 V |
| Planned duration | 24 h | 72 h |
| Observed duration | 2 h 53 min | 41 h 25 min |
| Requests started | 333 | 4,771 |
| Completed requests | 332 | 4,770 |
| Successful requests | 332 | 4,767 |
| Handled request failures | 0 | 3 |
| Interrupted requests | 1 | 1 |
| Observed kernel panics | 1 | 0 |
| Termination | Fatal kernel panic | Manual stop |

The second stress test remained operational for approximately 14.36 times the observed duration of the first test.

The comparison demonstrates substantially longer observed operation under the previously failing workload.

It does not establish a measured fourteenfold improvement in hardware reliability.

The first test ended in a fatal failure.

The second test was manually terminated while the system remained operational.

Its eventual failure time, if any, is unknown.

## Application-level reliability during test B

The extended comparative test completed 4,770 requests.

Of these:

- 4,767 completed successfully.
- Two returned HTTP 503.
- One encountered a connection timeout.

All three ordinary request failures were handled by the application.

The application continued executing subsequent requests without an observed system-wide failure.

The completed-request success rate was:

```text
4767 / 4770 × 100 = approximately 99.9371%
```

The final request was interrupted by the intentional service stop and is excluded from the completed-request total.

The request success rate describes application-level outcomes.

It is not a hardware reliability measurement.

The ability to continue operating after ordinary HTTP and connection failures is particularly relevant to the original dashboard's intended unattended operation.

## Thermal assessment

The Raspberry Pi Zero W operated without a heatsink or active cooling throughout the comparative experiments.

The following temperature observations were recorded:

| Temperature metric | Baseline monitoring | Stress test B |
|---|---:|---:|
| Minimum | 34.70 °C | 34.20 °C |
| Average | 37.78 °C | 38.67 °C |
| Maximum | 40.60 °C | 40.60 °C |

The average recorded temperature during stress test B was approximately 0.89 °C higher than during baseline monitoring.

The maximum observed temperature remained unchanged.

The stress test B temperature analysis included 149,088 heartbeat records.

No recorded temperature reached 45 °C.

Temperature was sampled approximately every ten seconds and reused in intermediate heartbeat records.

The dataset therefore contains repeated temperature values.

The baseline and stress-test observation periods differed in workload, voltage configuration, diagnostic activity, and potentially ambient temperature.

The observed average temperature difference cannot be attributed exclusively to the voltage adjustment.

No direct power consumption measurements were performed.

## Cooling decision

Additional cooling was not considered immediately necessary under the observed test conditions.

The current plan is to retain the original hardware without a heatsink until the final enclosure has been evaluated.

The enclosure may change airflow and heat dissipation.

Temperature monitoring will therefore continue during normal dashboard operation.

The need for additional cooling will be evaluated using actual operating measurements rather than assuming that a heatsink is required.

The final enclosure's thermal behavior has not yet been verified.

## Decision to conclude isolated testing

Stress test B was intentionally stopped on 2026-12-05 at approximately 14:34:15 EET.

The analyzed application interval was:

```text
41 hours, 24 minutes, 52 seconds
```

The test had not reached its originally planned 72-hour duration.

The decision to stop the experiment was based on:

- The substantially longer observed operation compared with test A.
- More than 4,700 successfully completed HTTPS requests.
- Continued independent heartbeat activity.
- No observed unexpected system reboot.
- No observed kernel panic during the completed interval.
- Normal observed operating temperatures.
- The objective of returning to the original dashboard development.

A separate extended preview-only test was not performed after the voltage adjustment.

Instead, the physical e-paper dashboard was returned directly to normal operation with the diagnostic infrastructure remaining active.

This was a deliberate project decision.

The comparative test is therefore documented as a successful 41-hour observation period rather than a completed 72-hour stability certification.

## Evidence preservation

Before returning to normal dashboard operation, the diagnostic evidence was archived.

Three principal investigation archives were created.

| Archive | Approximate size |
|---|---:|
| Baseline monitoring | 73 MiB |
| Captured kernel panic | 82 MiB |
| Comparative stress test B | 206 MiB |
| Combined archived data | 361 MiB |

The archive directories are:

```text
~/zero-diagnostics/archive/baseline-20261202/
~/zero-diagnostics/archive/kernel-panic-20261203/
~/zero-diagnostics/archive/stress-test-b-20261205/
```

These directories are located on the independent Raspberry Pi 4 diagnostic collector.

The archives contain combinations of:

- Application-stage diagnostic events.
- UDP system heartbeat records.
- UART heartbeat records.
- Kernel console output.
- Targeted HTTPS packet captures.

The raw diagnostic evidence is retained locally.

Only selected and reviewed excerpts are included in the public repository.

## Archive integrity verification

The final comparative stress-test archive contained 23 diagnostic data files.

A SHA-256 checksum manifest was generated after copying the files.

The checksum generation procedure was:

```bash
find . -type f ! -name SHA256SUMS -print0 \
    | sort -z \
    | xargs -0 sha256sum > SHA256SUMS
```

The manifest was subsequently verified using:

```bash
sha256sum -c SHA256SUMS
```

All 23 diagnostic data files passed checksum verification.

The earlier baseline and kernel panic archives did not receive separate checksum manifests at the time of creation.

The collectors remained active during archival.

The archived copies therefore do not represent an atomic snapshot of all diagnostic channels.

Checksum verification establishes the integrity of the archived copies but does not independently establish capture completeness.

## Return to production operation

The original weather dashboard service was restored on 2026-12-05.

Before starting the production service, the following conditions were verified:

- The isolated HTTPS stress-test service was inactive.
- The preview-only test service was inactive.
- The production dashboard service was inactive.
- The expected SPI devices were available.
- The original display remained connected.
- The reported core voltage remained 1.4000 V.
- The independent diagnostic services remained operational.

The production service was then started:

```bash
sudo systemctl start epaper-dashboard.service
```

The first production refresh cycle completed successfully.

Physical display operation was independently confirmed by visual inspection.

Automatic startup was subsequently enabled:

```bash
sudo systemctl enable epaper-dashboard.service
```

Enabling the service did not require restarting the already running dashboard process.

## First production refresh cycle

The production dashboard was started at approximately:

```text
2026-12-05 15:00:20 EET
```

The first complete refresh cycle finished at approximately:

```text
2026-12-05 15:00:35 EET
```

The remote application-stage diagnostic log recorded successful completion of the expected processing stages.

These included:

- Dashboard subprocess startup.
- COSY BARO measurement retrieval.
- DHT22 HTTPS request execution.
- DHT22 response validation.
- Measurement cache update.
- Dashboard image rendering.
- E-paper initialization.
- Physical display update.
- E-paper sleep operation.
- Successful dashboard subprocess termination.

Selected measured stage durations were:

| Operation | Approximate duration |
|---|---:|
| COSY BARO retrieval | 0.330 s |
| DHT22 HTTPS request | 3.038 s |
| E-paper initialization | 0.194 s |
| E-paper display operation | 2.684 s |
| E-paper sleep operation | 2.111 s |
| Complete refresh subprocess cycle | 13.724 s |

The listed operations do not represent every intermediate processing stage.

Their individual durations should not be expected to sum exactly to the complete cycle duration.

Both independent heartbeat channels continued operating after the physical display update.

The first successful refresh demonstrated that the original dashboard could resume normal operation with the adjusted voltage configuration.

It does not independently establish long-term production stability.

## Production service configuration

The production dashboard is managed through:

```text
epaper-dashboard.service
```

An illustrative version of the deployed service configuration is:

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

The username and deployment paths are illustrative.

The actual deployment uses the corresponding local values.

The dashboard refresh loop launches a separate Python subprocess for each refresh operation.

The subprocess has a configured timeout of 120 seconds.

A 300-second delay is applied after each completed refresh attempt.

The resulting interval between refresh starts therefore includes the execution time of the preceding refresh operation.

The systemd restart policy provides recovery from certain service-level failures.

It cannot independently recover a system that has entered a fatal kernel panic state.

## Current service configuration

As of 2026-12-05, the Raspberry Pi Zero W uses the following service configuration.

| Service | Runtime state | Automatic startup |
|---|---|---|
| `epaper-dashboard.service` | Active | Enabled |
| `epaper-diagnostics.service` | Active | Enabled |
| `zero-heartbeat.service` | Active | Enabled |
| `zero-uart-heartbeat.service` | Active | Enabled |
| `epaper-preview-test.service` | Inactive | Disabled |
| `dht22-stress-test.service` | Inactive | Disabled |

The Raspberry Pi 4 diagnostic collector uses:

| Service | Runtime state | Automatic startup |
|---|---|---|
| `zero-udp-diagnostics.service` | Active | Enabled |
| `zero-heartbeat-receiver.service` | Active | Enabled |
| `zero-uart-receiver.service` | Active | Enabled |
| `zero-https-capture.service` | Active | Enabled |

These states describe the configuration verified during the return to production operation.

They are not live service status indicators.

## Continued production monitoring

The diagnostic infrastructure remains active during normal dashboard operation.

This provides continued visibility into:

- Individual dashboard refresh stages.
- HTTPS request execution.
- Application subprocess outcomes.
- System uptime.
- Available memory.
- CPU utilization.
- CPU temperature.
- Wireless interface statistics.
- Independent UART heartbeat continuity.
- Kernel console messages.
- Targeted HTTPS network activity.

The Raspberry Pi Debug Probe remains physically connected.

The remote collector continues preserving diagnostic evidence independently of the monitored device.

This allows a future recurrence to be investigated without rebuilding the diagnostic infrastructure.

## Lightweight operational checks

The original Raspberry Pi Zero W has limited CPU and memory resources.

Routine inspection should therefore favor short, targeted commands rather than unnecessarily large diagnostic output.

### Production service status

```bash
systemctl is-active epaper-dashboard.service
systemctl is-enabled epaper-dashboard.service
```

### Independent diagnostic service status

```bash
systemctl is-active \
    epaper-diagnostics.service \
    zero-heartbeat.service \
    zero-uart-heartbeat.service
```

### Basic system health

```bash
uptime
free -m
vcgencmd measure_temp
vcgencmd measure_volts core
vcgencmd get_throttled
```

### Remote application-stage events

On the Raspberry Pi 4:

```bash
tail -n 25 ~/zero-diagnostics/zero-events.log
```

### Remote UDP heartbeat

```bash
tail -n 1 ~/zero-diagnostics/zero-heartbeat.log
```

### Remote UART heartbeat and console output

```bash
tail -n 10 ~/zero-diagnostics/zero-uart.log
```

### Remote collector service status

```bash
systemctl is-active \
    zero-udp-diagnostics.service \
    zero-heartbeat-receiver.service \
    zero-uart-receiver.service \
    zero-https-capture.service
```

These commands provide a lightweight operational overview.

More extensive diagnostic analysis can be performed on the Raspberry Pi 4 rather than placing unnecessary additional load on the Zero W.

## Local diagnostic deployment detail

The local system health monitor was reorganized within the Git repository during the investigation.

Its maintained source location is:

```text
diagnostics/zero/monitor.py
```

However, the existing deployed systemd service continues using the earlier local path:

```text
diagnostics/monitor.py
```

The earlier file remains present on the monitored device as an untracked local file.

This is a known deployment difference.

The existing file must not be removed before the corresponding systemd service configuration has been migrated.

A future cleanup should:

1. Verify the maintained monitor implementation.
2. Update the service to use the maintained source path.
3. Preserve existing diagnostic data.
4. Validate the updated service configuration.
5. Restart the monitor service.
6. Confirm continued diagnostic output.
7. Remove the obsolete local implementation only after verification.

This cleanup was intentionally deferred during the stability investigation to avoid unnecessary changes to the active monitoring configuration.

## Recovery procedure if the failure returns

If the Raspberry Pi Zero W becomes unresponsive again, preserving the diagnostic evidence should take priority over immediately power-cycling the device.

The independent Raspberry Pi 4 collector should be inspected first.

The recommended investigation sequence is:

1. Check the latest application-stage events.
2. Check the latest UDP heartbeat.
3. Check the latest UART heartbeat.
4. Inspect recent kernel console output.
5. Verify the remote collector services.
6. Inspect relevant network packet captures.
7. Preserve the affected diagnostic interval.
8. Generate and verify archive checksums.
9. Recover the monitored device when the available evidence has been preserved.
10. Inspect the recovered operating configuration.

The precise recovery action depends on the observed failure state.

If the device remains responsive, an orderly shutdown or reboot is preferable to interrupting its power supply.

If the device has entered a fatal kernel panic state and cannot be recovered normally, a physical power cycle may be necessary.

Repeated uncontrolled power interruptions can introduce additional filesystem risks.

## Rollback procedure

The original boot configuration was preserved before applying the voltage adjustment.

A rollback is therefore possible if the adjustment needs to be removed.

The rollback was not performed during the completed comparative investigation.

The following procedure describes a possible future recovery or controlled reversal.

It must not be interpreted as an experiment that has already been completed.

### Inspect the current configuration

Before making further changes:

```bash
sudo diff -u \
    /boot/config.txt.before-over-voltage-20261203 \
    /boot/config.txt
```

Review the differences carefully.

The current boot configuration may contain additional legitimate changes introduced after the original backup was created.

Restoring the entire original file would also remove those later changes.

### Preserve the current configuration

Create a separate backup before performing any rollback:

```bash
sudo cp -a /boot/config.txt \
    "/boot/config.txt.before-rollback-$(date +%Y%m%d-%H%M%S)"
```

This preserves the current configuration without overwriting the original pre-mitigation backup.

### Remove the mitigation

If later boot configuration changes must be retained, edit the current configuration and remove only the investigation-specific voltage setting and its associated comments.

The `[all]` section should only be removed if it was introduced exclusively for this configuration block and is not required by subsequent settings.

The file can be edited using:

```bash
sudoedit /boot/config.txt
```

Alternatively, if inspection confirms that the original backup differs only by the investigation-specific configuration block, the complete original file may be restored:

```bash
sudo cp -a \
    /boot/config.txt.before-over-voltage-20261203 \
    /boot/config.txt
```

These are alternative rollback methods.

Both should not be applied unnecessarily.

### Verify and reboot

Inspect the resulting configuration before rebooting.

Confirm that the investigation-specific voltage adjustment has been removed and that unrelated boot settings remain intact.

Then reboot:

```bash
sudo reboot
```

After the reboot, inspect:

```bash
vcgencmd measure_volts core
vcgencmd measure_clock arm
vcgencmd measure_temp
vcgencmd get_throttled
```

The diagnostic services should also be verified.

Returning to the original voltage configuration may reintroduce the previously observed instability.

A rollback experiment should therefore only be performed for a specific diagnostic or operational reason.

## Why a controlled reversal was not performed

An A-B-A experimental sequence could provide stronger evidence of a causal relationship between the voltage adjustment and the observed stability improvement.

Such a sequence would involve:

- Test A at the original voltage.
- Test B at the increased voltage.
- A subsequent test at the original voltage.

However, the original configuration had already produced a captured fatal kernel panic.

Deliberately returning to the previously failing configuration would introduce additional downtime and the possibility of further abrupt system failures.

The immediate project objective was to restore the original dashboard and continue development.

A controlled reversal was therefore not performed.

This decision limits the strength of the causal conclusions but avoids unnecessary failure reproduction when a practical mitigation is already available.

## Hardware watchdog considerations

A hardware watchdog was considered during the investigation but was not enabled as a new recovery mechanism.

Automatic rebooting could have obscured the original failure state and complicated evidence collection.

The independent diagnostic infrastructure was prioritized instead.

A watchdog may become useful for future unattended production operation.

However, it should be considered separately from the root-cause investigation.

A watchdog can improve automatic recovery from some failure conditions.

It does not repair the underlying kernel, firmware, or hardware fault.

Any future watchdog implementation should be evaluated with attention to:

- Preservation of diagnostic evidence.
- Recovery behavior after a fatal failure.
- Prevention of repeated reboot loops.
- Interaction with existing systemd restart policies.
- Filesystem integrity.
- Appropriate timeout configuration.

No watchdog-based recovery experiment was completed during this investigation.

## Alternative hardware

A Raspberry Pi Zero 2 W was obtained during the investigation.

It remains available as an alternative deployment platform.

The original Raspberry Pi Zero W was not replaced during the comparative stress tests.

This was intentional.

Replacing the monitored device would have changed several experimental variables simultaneously.

The Zero 2 W differs from the original Zero W in processor architecture, processing capacity, and platform implementation.

A successful test on the replacement platform would not independently establish the original device's failure mechanism.

The replacement device remains useful if:

- The original device continues experiencing fatal failures.
- Additional performance becomes necessary.
- A controlled platform comparison is desired.
- Long-term unattended reliability cannot be achieved with the original device.

No comparative Zero 2 W stability results are presented in this investigation.

## Resumption of dashboard development

Following the return to production operation, the original dashboard development was resumed.

The atmospheric pressure trend feature was verified on 2026-12-05.

The feature maintains a limited local history of valid atmospheric pressure measurements and calculates the pressure change over an approximately three-hour interval.

The implementation includes:

- A 24-hour measurement retention period.
- A three-hour comparison interval.
- A 15-minute comparison tolerance.
- A 0.5 hPa trend threshold.
- Timestamp validation.
- Duplicate measurement handling.
- Atomic replacement of the history file.
- Graceful handling of unavailable or invalid history.

The physical dashboard displays a rising, stable, or falling pressure trend indicator when sufficient valid measurement history is available.

The feature was verified using both automated tests and real measurement history.

## Automated application tests

The application test suite was executed on the Windows development workstation.

The command was:

```powershell
python -m unittest discover -s tests -v
```

The recorded result was:

```text
Ran 44 tests

OK
```

All 44 tests passed.

The test suite includes coverage for:

- COSY BARO measurement handling.
- DHT22 measurement handling.
- Dashboard behavior.
- Atmospheric pressure history and trend calculation.

The automated tests validate application behavior under the covered conditions.

They do not constitute a hardware stability test or proof of kernel reliability.

## Physical pressure trend verification

After the dashboard had operated for several hours, its pressure history was inspected.

The recorded observations included:

| Metric | Result |
|---|---:|
| Valid stored measurements | 43 |
| Available history duration | 4 h 12 min |
| Latest atmospheric pressure | 1027.1 hPa |
| Calculated trend | Falling |

The corresponding falling pressure trend indicator was visually confirmed on the physical e-paper display.

This established that the original application development could continue while the diagnostic infrastructure remained active.

The pressure trend feature is separate from the voltage mitigation and does not provide independent proof of long-term hardware stability.

## Development and deployment workflow

The project retains its existing development workflow:

```mermaid
flowchart LR
    DEV["Windows development workstation"]
    EDIT["VSCodium"]
    TEST["Automated tests"]
    GIT["Git repository"]
    REMOTE["GitHub"]
    ZERO["Raspberry Pi Zero W"]
    PI4["Raspberry Pi 4 collector"]

    DEV --> EDIT
    EDIT --> TEST
    TEST --> GIT
    GIT --> REMOTE
    REMOTE -->|"Pull application changes"| ZERO
    REMOTE -->|"Pull diagnostic changes"| PI4
```

Application and diagnostic source changes are maintained in the Git repository.

Changes are developed and reviewed on the development workstation before deployment.

Deployment-specific configuration, systemd service files, diagnostic logs, and local hardware configuration may require separate administration.

The firmware voltage adjustment is a local device configuration change.

It is not automatically applied by pulling the application repository.

This separation prevents the mitigation from being unintentionally applied to unrelated Raspberry Pi installations.

## Future maintenance priorities

The following activities remain relevant after the completed investigation.

| Priority | Activity |
|---|---|
| Immediate | Continue normal dashboard operation |
| Immediate | Preserve active diagnostic monitoring |
| Ongoing | Observe temperature and system stability |
| Ongoing | Continue original dashboard development |
| Later | Evaluate final enclosure temperatures |
| Later | Migrate the local monitor service to the maintained source path |
| Later | Review diagnostic storage retention |
| Later | Evaluate whether continuous packet capture remains necessary |
| Optional | Analyze archived test B heartbeat continuity |
| Optional | Perform deeper TLS packet analysis |
| Optional | Evaluate watchdog-based recovery |
| Conditional | Compare kernel or firmware versions if failures recur |
| Conditional | Evaluate the available Zero 2 W as an alternative |

These activities are not all prerequisites for normal dashboard operation.

Additional investigation should be driven by operational requirements and new evidence rather than repeating completed experiments without a specific objective.

## Diagnostic overhead considerations

The independent monitoring infrastructure was intentionally designed to be lightweight.

The Zero W transmits most high-frequency diagnostic data to the remote collector instead of continuously writing it to its local microSD card.

Nevertheless, the diagnostic infrastructure consumes some CPU time, memory, wireless bandwidth, and serial bandwidth.

A controlled comparison of production operation with and without the complete diagnostic infrastructure has not been performed.

The current decision is to retain the diagnostic components during the initial production observation period.

If long-term operation remains stable, the monitoring configuration can later be reviewed.

Possible adjustments include:

- Reducing heartbeat frequency.
- Reducing routine application-stage logging.
- Disabling continuous packet capture when no longer required.
- Retaining independent UART capture for kernel failures.
- Adjusting remote log retention.
- Consolidating overlapping monitoring functions.

Any reduction in diagnostic coverage should consider the possibility of losing evidence if the original failure returns.

## Investigation lessons

### Independent diagnostic channels are essential

Network-based monitoring alone could not establish the underlying failure.

The independent UART connection provided the decisive kernel-level evidence.

Diagnostic channels should be selected with attention to their shared dependencies.

### Preserve evidence before recovery

A failed embedded system may not retain its final diagnostic output locally.

Remote evidence collection allows investigation to continue even when the monitored device requires a physical power cycle.

### Isolate workloads progressively

Removing physical display updates, rendering, cache operations, and unrelated application components narrowed the relevant failure condition.

The isolated HTTPS workload reproduced the kernel panic without requiring the complete dashboard.

### Search known issues early

Existing vendor issue reports, kernel repositories, and relevant technical community discussions should be investigated early when recurring kernel, driver, firmware, or hardware failures are suspected.

The upstream Raspberry Pi issue provided a practical mitigation hypothesis that substantially influenced the final experimental direction.

### Change one relevant variable at a time

Retaining the original hardware and workload made the comparative voltage experiment more informative than immediately replacing the device.

Unavoidable or supporting changes should still be documented.

### Distinguish application errors from system failures

An HTTP 503 response or connection timeout is an ordinary application-level failure condition.

A fatal kernel panic is a fundamentally different class of failure.

The comparative test demonstrated that ordinary request failures could be handled without interrupting continued system operation.

### Distinguish mitigation from root cause

The voltage adjustment was associated with substantially improved observed stability.

This does not establish the precise underlying memory corruption mechanism.

A practical mitigation can be useful even when definitive root-cause verification remains incomplete.

### Avoid unnecessary replacement hardware

The original Raspberry Pi Zero W remained usable after the evaluated mitigation.

The replacement platform remains available without having been introduced into the completed comparison.

## Remaining uncertainties

The following questions remain unresolved:

- What originally caused the invalid kernel memory access?
- Was the underlying fault primarily hardware-related, software-related, or an interaction between both?
- Did every earlier system freeze involve the same kernel panic?
- Did a particular network packet or SDIO operation expose the failure?
- Would another kernel or wireless firmware version behave differently?
- Would the original voltage configuration reliably reproduce the failure again?
- Will the current configuration remain stable over substantially longer production periods?
- How will the final enclosure affect operating temperatures?
- What are the long-term electrical effects of the voltage adjustment?

The investigation did not attempt to answer every possible hardware and software question before restoring practical operation.

The remaining uncertainties are documented explicitly to avoid presenting the mitigation as a fully verified component-level repair.

## Final outcome

As of 2026-12-05, the investigation has achieved the following practical outcomes:

- The original Raspberry Pi Zero W remains in use.
- The recurring failure was reproduced under an isolated workload.
- A fatal Linux kernel panic was captured independently.
- The wireless SDIO execution context was identified.
- The final network connection was characterized.
- A relevant upstream mitigation hypothesis was identified.
- A small core voltage adjustment was implemented.
- The reported core voltage increased by 50 mV.
- The CPU frequency configuration remained unchanged.
- The previously failing workload operated for more than 41 hours without an observed kernel panic.
- More than 4,700 HTTPS requests completed successfully during the comparative test.
- No excessive operating temperature was observed.
- Diagnostic evidence was preserved.
- The physical e-paper dashboard was returned to normal operation.
- Automatic production startup was restored.
- Independent monitoring remains active.
- Original application development has resumed.

The project has therefore progressed from recurring unexplained system freezes to a documented kernel-level failure, an experimentally supported mitigation, and restored production operation.

The mitigation is retained while long-term stability continues to be evaluated.

The definitive underlying root cause remains unresolved.

## References

- [Raspberry Pi Linux issue #5572](https://github.com/raspberrypi/linux/issues/5572)
- [Raspberry Pi configuration documentation](https://www.raspberrypi.com/documentation/computers/config_txt.html)
- [Raspberry Pi firmware diagnostic commands](https://www.raspberrypi.com/documentation/computers/os.html)
- [Raspberry Pi Debug Probe documentation](https://www.raspberrypi.com/documentation/microcontrollers/debug-probe.html)
- [Linux kernel documentation](https://docs.kernel.org/)

## Related documentation

- [Investigation overview](README.md)
- [Investigation timeline](investigation-timeline.md)
- [Diagnostic architecture](diagnostic-architecture.md)
- [Hardware setup](hardware-setup.md)
- [Baseline stability test](baseline-test.md)
- [HTTPS stress testing](https-stress-test.md)
- [Kernel panic analysis](kernel-panic-analysis.md)
- [Packet capture analysis](packet-capture-analysis.md)

---

[Back to investigation overview](README.md)
