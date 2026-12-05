# Low-power firmware: sleep modes, wake sources, state machine, radio, code

Sleep currents below are typical values at 25 C from vendor documents, for the chip alone; the
board adds more. Check the current reference manual and datasheet of your exact part.

Contents
1. The power state machine
2. Sleep modes per chip family
3. Rules for low-power firmware
4. Before sleep and after wake
5. Code examples
6. RTOS: tickless idle
7. Radio strategies
8. Watchdog, debug and brown-out in sleep
9. Power settings in one file
10. Tests

---

## 1. The power state machine

Draw it first (`docs/power/states.md`); every state lists what is on and what wakes it.

```mermaid
stateDiagram-v2
    [*] --> Sleep
    Sleep --> Measure: RTC alarm (every 15 min)
    Measure --> Sleep: value stored
    Measure --> Send: hourly or value changed > limit
    Sleep --> Alarm: alarm input (EXTI, any time)
    Alarm --> Send: immediately
    Send --> Sleep: sent or 3 tries failed
    Sleep --> LowBattery: loaded voltage < 3.2 V
    LowBattery --> Sleep: warning sent (daily)
```

| State | On | Wake / exit | Current | Time |
|---|---|---|---|---|
| Sleep | RTC, RAM retention, alarm input | RTC alarm, alarm pin | 1.8 uA | rest of the time |
| Measure | MCU 4 MHz, sensor rail, ADC | done | 1.2 mA | 20 ms |
| Send | Radio TX / RX windows | done or timeout | 40 mA / 11 mA | 1.2 s |
| Alarm | Same as Send | done | - | rare |

This table is also the input for `scripts/battery_life.py`.

## 2. Sleep modes per chip family

| Family | Modes (lightest to deepest) | Deep sleep with RTC (about) | What is lost / notes |
|---|---|---|---|
| STM32L4 / L4+ / U5 | Sleep, Low-power run, Stop 0/1/2, Standby, Shutdown | Stop 2 with RTC: 1-3 uA; Standby: under 1 uA; Shutdown: tens of nA | Stop keeps RAM and registers; Standby loses RAM (except backup / SRAM2 option), wakes like a reset; Shutdown loses the brown-out detector too |
| STM32G0 / C0 / F0 | Sleep, Stop, Standby, Shutdown | Stop: a few uA | Check whether RAM is kept in Standby |
| STM32WL / WB (radio) | Same as L4 + radio sleep | Stop 2: 1-2 uA | Radio must be put to sleep separately |
| ESP32 family | Modem sleep, light sleep, deep sleep, hibernation | Deep sleep: about 5-20 uA chip (depends on chip and what stays on); boards often 100 uA or more | Deep sleep restarts from reset; keep data in RTC memory (`RTC_DATA_ATTR`); ULP / LP core can measure without waking the main CPU |
| Nordic nRF52 / nRF53 / nRF54 | System ON idle, System OFF | System ON with RTC: about 1.5-3 uA; System OFF: under 1 uA | System OFF restarts from reset; wake by pin, NFC, LPCOMP |
| Silicon Labs EFR32 / EFM32 | EM1, EM2, EM3, EM4 | EM2 with RTC: about 1-2 uA | EM4 restarts from reset |
| TI MSP430FR | LPM0-LPM4, LPM3.5, LPM4.5 | LPM3 with RTC: under 1 uA | FRAM keeps data without power; LPMx.5 restarts |
| RP2040 | Sleep, dormant | Hundreds of uA for the chip in dormant | Not suitable for coin-cell products; RP2350 has better power-down modes (check the datasheet) |
| AVR (ATmega328P etc.) | Idle, power-down, power-save | Power-down with watchdog: a few uA | Disable ADC and BOD before sleep if allowed |

Choose the deepest mode where: the wake latency meets the safety limit, the needed RAM is kept
(or the state is saved), and the wake source exists in that mode.

## 3. Rules for low-power firmware

1. **Event-driven.** The main loop ends in sleep; interrupts, RTC alarms and radio events wake
   it. No polling loops, no `delay()` busy waits longer than a few microseconds.
2. **Race to sleep.** Do the work fast and go back to sleep; usually lower energy than running
   slowly. Exception: when the active current is dominated by fixed parts (regulator, radio),
   test both.
3. **Hardware does the waiting.** DMA for transfers, timers / LPTIM for timing, comparators and
   the ULP core for thresholds, sensor FIFOs and wake-on-motion interrupts.
4. **Batch.** Store measurements and send several in one radio message.
5. **Every wait has a timeout,** especially radio connect, sensor ready and GPS fix; a failed
   network must not keep the radio on for minutes.
6. **Count wakes.** Keep counters of wake reasons, radio time and retries; read them in tests
   and send a daily summary.
7. **Safety path first.** The alarm input is a wake source in every sleep state; alarm handling
   does not wait for a scheduled job.

## 4. Before sleep and after wake

Before sleep:
- Stop or power down peripherals not needed: ADC, DAC, comparators, references, timers, UART
  (and its clock), SPI, I2C; sensors to their sleep mode; external flash to deep power-down.
- Switched rails off; then signal pins to those chips low or analog (no back-powering).
- **GPIO:** unused pins to analog mode (lowest leakage on STM32) or as the vendor recommends;
  outputs at the level that draws no current; inputs pulled to a defined level.
- Clear pending interrupts and wake flags, otherwise the chip wakes at once.
- Make sure no debug-in-sleep option is enabled in release builds.

After wake:
- Restore the system clock (many chips wake on an internal oscillator), then peripherals.
- Read and log the wake reason.
- Re-initialise only what this wake needs.

## 5. Code examples

STM32L4 (HAL), Stop 2 with RTC wake-up timer. Function names exist in the STM32L4 HAL; on other
families check the name and parameters (some HAL versions add an extra parameter to
`HAL_RTCEx_SetWakeUpTimer_IT`).

```c
/* power.c - enter Stop 2 for a number of seconds, then restore clocks */
#include "power.h"
#include "power_config.h"

extern RTC_HandleTypeDef hrtc;
void SystemClock_Config(void);

void power_sleep_seconds(uint32_t seconds)
{
    board_prepare_for_sleep();            /* sensor rail off, pins to analog, flash deep power-down */

    HAL_RTCEx_DeactivateWakeUpTimer(&hrtc);
    /* ck_spre = 1 Hz: counter value is seconds - 1 (max 65536 s with this setting) */
    HAL_RTCEx_SetWakeUpTimer_IT(&hrtc, seconds - 1U, RTC_WAKEUPCLOCK_CK_SPRE_16BITS);

    HAL_SuspendTick();                    /* SysTick would wake the core every 1 ms */
    HAL_PWREx_EnterSTOP2Mode(PWR_STOPENTRY_WFI);

    /* ---- execution continues here after wake-up ---- */
    SystemClock_Config();                 /* Stop 2 wakes on MSI / HSI: restore the clock tree */
    HAL_ResumeTick();
    HAL_RTCEx_DeactivateWakeUpTimer(&hrtc);
    board_restore_after_sleep();
}
```

ESP32 (ESP-IDF), deep sleep with timer and a wake pin:

```c
#include "esp_sleep.h"
#include "driver/rtc_io.h"

RTC_DATA_ATTR static uint32_t boot_count;     /* kept in RTC memory through deep sleep */

void go_to_deep_sleep(uint64_t seconds)
{
    esp_sleep_enable_timer_wakeup(seconds * 1000000ULL);
    esp_sleep_enable_ext0_wakeup(GPIO_NUM_4, 0);   /* alarm input, active low (RTC GPIO only) */
    rtc_gpio_pullup_en(GPIO_NUM_4);
    rtc_gpio_pulldown_dis(GPIO_NUM_4);
    esp_deep_sleep_start();                        /* does not return: next run starts at app_main */
}

void app_main(void)
{
    boot_count++;
    esp_sleep_wakeup_cause_t cause = esp_sleep_get_wakeup_cause();
    /* ... measure, send if needed, depending on cause ... */
    go_to_deep_sleep(POWER_MEASURE_PERIOD_S);
}
```

Check the wake-up API for your chip (ext0 exists on ESP32 / S2 / S3; ESP32-C3 / C6 use
`esp_deep_sleep_enable_gpio_wakeup`).

Zephyr (nRF and others): the idle thread enters the low-power state automatically when all
threads sleep; use `k_sleep()` and events, enable `CONFIG_PM_DEVICE` / device runtime power
management for peripherals, and turn off the UART console in release (`CONFIG_SERIAL=n` or
runtime suspend), since an enabled UART receiver keeps clocks running. Full power-off (System
OFF on nRF) with `sys_poweroff()` in recent Zephyr versions; wake configured on a GPIO.

MicroPython:

```python
import machine, esp32

ALARM_PIN = machine.Pin(4, machine.Pin.IN, machine.Pin.PULL_UP)
esp32.wake_on_ext0(pin=ALARM_PIN, level=esp32.WAKEUP_ALL_LOW)

def measure_and_send():
    ...

if machine.reset_cause() == machine.DEEPSLEEP_RESET:
    pass                     # woke from deep sleep: read machine.wake_reason() if needed
measure_and_send()
machine.deepsleep(15 * 60 * 1000)   # ms; the program starts again from boot.py / main.py
```

## 6. RTOS: tickless idle

FreeRTOS:

```c
/* FreeRTOSConfig.h */
#define configUSE_TICKLESS_IDLE                 2   /* 1 = port's SysTick version; 2 = your own
                                                       vPortSuppressTicksAndSleep using LPTIM/RTC */
#define configEXPECTED_IDLE_TIME_BEFORE_SLEEP   5   /* ticks */
#define configPRE_SLEEP_PROCESSING(x)   power_pre_sleep(&(x))   /* can set x = 0 to cancel */
#define configPOST_SLEEP_PROCESSING(x)  power_post_sleep(x)
```

- With the default SysTick version (1) the core only reaches sleep, not stop: for deep sleep
  provide a tick-suppression function that uses a low-power timer (LPTIM / RTC), or use the
  vendor's example (STM32CubeMX can generate it for some families).
- Tasks must block on queues, notifications or event groups with timeouts, never spin.
- One periodic task waking every 1 ms (for example a software timer for LEDs) destroys
  tickless idle: check the wake counter.

## 7. Radio strategies

| Radio | Do | Avoid |
|---|---|---|
| BLE | Long advertising interval when idle; long connection interval with peripheral latency; send notifications in bursts; lowest TX power that gives the range; DC-DC enabled | Short interval "to be safe", scanning continuously, keeping a connection open with nothing to send |
| LTE-M / NB-IoT | PSM + RAI so the module sleeps right after sending; small payloads (UDP, CoAP, LwM2M, MQTT-SN); keep the session (no new TLS handshake each time: use session resumption or DTLS connection ID) | Detaching and re-attaching every time, full TLS handshake per message, poor antenna (more retries, higher power) |
| LoRaWAN | Class A; ADR; unconfirmed uplinks; join once and keep the session in non-volatile memory; respect the duty cycle | Rejoining after every reset, confirmed uplinks for every message |
| Wi-Fi | Static IP, stored channel and BSSID for fast connect; power-save mode with listen interval; or connect - send - off for rare messages | DHCP and full scan every wake, keeping the radio on idle |
| Any | Measure the charge of one transmission and multiply by the real number of tries | Assuming the network always answers the first time |

## 8. Watchdog, debug and brown-out in sleep

- **Independent watchdog** usually keeps running in Stop / Standby. Either wake before it
  expires, or freeze it in low-power modes with the option bytes where the chip allows it (for
  example IWDG_STOP / IWDG_STDBY on STM32L4), and document the choice.
- **Debug in sleep:** `DBGMCU` options (STM32) or an attached debugger keep clocks and the debug
  domain on; current can be hundreds of uA higher. Disable them in release builds and measure
  with the probe disconnected.
- **Brown-out detector** costs current on some chips (for example AVR); never disable it if
  flash writes or safe outputs depend on it.

## 9. Power settings in one file

```c
/* power_config.h - all power-related timing in one place.
 * Changing a value changes battery life: update docs/power/profile.txt and run battery_life.py. */
#ifndef POWER_CONFIG_H
#define POWER_CONFIG_H

#define POWER_MEASURE_PERIOD_S        (15U * 60U)  /* level measured every 15 min (requirement R-03) */
#define POWER_REPORT_PERIOD_S         (60U * 60U)  /* uplink every hour; budget: 40 mA x 1.2 s */
#define POWER_REPORT_CHANGE_LIMIT_MM  50U          /* send at once if level changed more than this */
#define POWER_RADIO_MAX_TRIES         3U           /* then give up until next period */
#define POWER_SENSOR_WARMUP_MS        15U          /* sensor datasheet: 10 ms start-up + margin */
#define POWER_LOW_BATTERY_MV          3200U        /* loaded voltage; leaves about 60 days at budget */
#define POWER_LOW_BATTERY_REPORT_S    (24U * 3600U)/* low-battery warning once a day */

#endif
```

## 10. Tests

| Test | Expected |
|---|---|
| Sleep floor (debugger off) | Within 20 % of the budget |
| Charge per measurement and per radio message | Within 20 % of the budget |
| Wake counter over 24 h | Matches the planned number; no unknown wake reasons |
| Alarm from deepest sleep | Message within the latency limit |
| Network missing for 24 h | Retries limited; average current stays inside the plan |
| Low-battery threshold (adjustable supply) | Warning sent at the planned voltage; alarm still works |
| Brown-out (slow ramp down / up) | No reset loop, no corrupted settings, outputs safe |
| Host unit tests of the power state machine | Every transition and timeout covered (see the testing skill) |
