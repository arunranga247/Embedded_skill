# Standards and regulations for low-power and battery products

Regulations change and are amended; check the current consolidated text before a product
decision. This file gives the map and the numbers engineers most often need.

Contents
1. Which standard covers what
2. Which ones apply to my product
3. Standby power for mains-powered products (EU ecodesign, IEC 62301)
4. Batteries: safety, performance, transport, labelling
5. Radio low-power features and duty-cycle rules
6. Comparing MCUs: EEMBC ULPMark and datasheet numbers
7. Alarm and safety products with batteries
8. Where to get the documents

---

## 1. Which standard covers what

| Standard / regulation | Scope | What it gives you |
|---|---|---|
| Regulation (EU) 2023/826 | Off mode, standby and networked standby of household and office equipment in the EU | Maximum power in low-power modes; power management required. Applies from 9 May 2025 (replaced Regulation (EC) 1275/2008) |
| IEC 62301 | Measurement of standby power | How to measure low-power modes (stability, averaging, uncertainty) |
| Regulation (EU) 2019/1782, US DOE Level VI | External power supplies (adapters) | No-load power and average efficiency limits |
| IEC 60086-1 / -2 | Primary (non-rechargeable) batteries | Sizes, designations, test conditions |
| IEC 60086-4 | Primary lithium batteries | Safety tests |
| IEC 62133-2 (India: IS 16046 Part 2) | Rechargeable lithium cells and batteries for portable use | Safety tests; in India under the BIS Compulsory Registration Scheme |
| IEC 61960-3 | Rechargeable lithium cells and batteries | Performance (capacity, cycle life) and marking |
| UN 38.3 (UN Manual of Tests and Criteria) | Transport of lithium cells and batteries | Tests needed before shipping by air, sea or road |
| IEC 62368-1 (Annex M) | Equipment containing batteries | Battery safety inside audio/video and IT equipment |
| UL 1642 / UL 2054 | Lithium cells / battery packs (US) | Safety |
| Regulation (EU) 2023/1542 (Battery Regulation) | All batteries in the EU | Labelling, CE marking, collection, removability and replaceability (from 18 Feb 2027, with derogations) |
| EEMBC ULPMark (CoreProfile, PeripheralProfile, CoreMark) | Microcontrollers | Comparable energy figures for sleep and active work |
| Bluetooth Core Specification | BLE | Advertising and connection parameters that set the energy |
| 3GPP Release 13+ (LTE-M, NB-IoT) | Cellular IoT | PSM and eDRX sleep features |
| LoRaWAN Link Layer (LoRa Alliance TS001) | LoRaWAN | Class A / B / C, ADR, duty-cycle handling |
| IEEE 802.11 power save, 802.11ax TWT | Wi-Fi | DTIM-based sleep, target wake time |
| IEEE 802.15.4, Thread, Zigbee | Mesh radios | Sleepy end devices, CSL |
| ETSI EN 300 220 + ERC Recommendation 70-03 | Short-range devices 25-1000 MHz in Europe (868 MHz) | Duty-cycle limits per sub-band |

## 2. Which ones apply to my product

| Product | Start with |
|---|---|
| Battery sensor / tracker with a radio | Battery: IEC 62133-2 or IEC 60086-4, UN 38.3, EU Battery Regulation; radio: band duty-cycle rules; RED for the radio (see the security skill for EN 18031) |
| Mains-powered household or office equipment sold in the EU | Regulation (EU) 2023/826 low-power modes, measured per IEC 62301; adapter per 2019/1782 |
| Product with a rechargeable lithium pack | IEC 62133-2 (India: IS 16046 with BIS registration), IEC 61960-3, UN 38.3, charger and protection design |
| Product sold in the EU with a portable battery | Battery Regulation: labelling now; removability by the end user from 18 Feb 2027 unless a derogation applies |
| Alarm or safety device on battery | Product standard battery and low-battery rules (section 7) come before energy saving |

## 3. Standby power for mains-powered products (EU ecodesign, IEC 62301)

Regulation (EU) 2023/826, from 9 May 2025, in two phases (values as published by the European
Commission and test houses; confirm in the consolidated text):

| Mode | From 9 May 2025 | From 9 May 2027 |
|---|---|---|
| Off mode | 0.50 W | 0.30 W |
| Standby (reactivation only) | 0.50 W | 0.50 W |
| Standby with information or status display | 0.80 W | 0.80 W |
| Networked standby, high network availability (HiNA) | 8 W | 7 W |
| Networked standby, other equipment | 2 W | 2 W |

Also required: a power management function that switches to standby / off after a reasonable
time, and networked equipment must offer a mode with the network ports off or deactivated
(tested with wired ports disconnected and wireless deactivated).

Design meaning: the whole product, including the power supply, must stay below the limit. A
cheap adapter with 0.3 W no-load loss leaves almost nothing for the electronics. Use a supply
with low no-load power, a standby rail that only powers the wake-up circuit, and switch the
main supply off.

Measure per IEC 62301: stable mode, enough averaging time, a power meter that is accurate at
low power, and the mains voltage and frequency of the target market.

## 4. Batteries: safety, performance, transport, labelling

- **Safety tests** (IEC 62133-2 for rechargeable lithium, IEC 60086-4 for primary lithium): the
  cell maker usually has them; keep the certificate in the technical file. A battery pack you
  assemble yourself (cells + protection + wires) needs its own tests.
- **Transport (UN 38.3):** lithium cells and batteries must pass the tests before shipping; a
  test summary must be available. Products with batteries inside also have shipping rules
  (state of charge limits for air transport of rechargeable lithium, packaging, labels).
- **Protection for rechargeable lithium:** over-charge, over-discharge, over-current and
  short-circuit protection; charge only within the cell's temperature range (often 0 to 45 C;
  check the datasheet); a thermistor for packs that charge in the field.
- **Primary lithium (Li-MnO2 coin cells, Li-SOCl2):** never charge; if there is another supply
  in the product, use series diodes or ideal-diode circuits so no current flows into the cell.
- **EU Battery Regulation (2023/1542):** CE marking and labels (capacity, chemistry, collection
  symbol), information for the user, and from **18 February 2027** portable batteries in
  products must be removable and replaceable by the end user, with listed exceptions where only
  an independent professional replaces them. The list of exceptions was widened by a delegated
  act in 2026; check the current text before designing a sealed product.
- **India:** rechargeable lithium cells and batteries need BIS registration under IS 16046;
  also follow the Battery Waste Management Rules for collection and marking.

## 5. Radio low-power features and duty-cycle rules

| Radio | Settings that set the energy | Typical low-power choice |
|---|---|---|
| BLE advertising | Advertising interval, TX power, payload length, number of channels | 1-2 s interval when nobody is connecting; fast for 30 s after a button press |
| BLE connection | Connection interval, peripheral latency, supervision timeout, data length (DLE), PHY | Long interval (100 ms - 1 s) with peripheral latency, so the device skips events when it has nothing to send |
| LTE-M / NB-IoT | PSM (T3412 extended periodic TAU, T3324 active timer), eDRX cycle, RAI (release assistance) | PSM for devices that only send; eDRX when the network must reach the device; ask the network operator what it grants |
| LoRaWAN | Class A, spreading factor (ADR), payload size, confirmed vs unconfirmed | Class A, ADR on for fixed devices, unconfirmed uplinks, small payloads |
| Wi-Fi | Power-save mode, DTIM listen interval, TWT (802.11ax), connection time | Light sleep with DTIM 3-10, static IP and stored channel to connect fast, or connect - send - power off |
| 802.15.4 / Thread / Zigbee | Sleepy end device poll period, CSL | Sleepy end device; parent buffers messages |

**Duty-cycle limits (Europe, 868 MHz, ETSI EN 300 220 with ERC Rec 70-03):** each sub-band has
a limit, for example 1 % in 868.0-868.6 MHz and 10 % in 869.4-869.65 MHz (check the current
tables and the national rules). 1 % means at most 36 s of transmission per hour. Other regions
have their own rules (dwell time and frequency hopping in the US 915 MHz band; WPC rules for the
865-867 MHz band in India). The firmware must enforce the limit, also during retries.

## 6. Comparing MCUs: EEMBC ULPMark and datasheet numbers

- ULPMark-CoreProfile: energy for a fixed workload plus sleep; PeripheralProfile: with ADC,
  RTC, serial, PWM; ULPMark-CoreMark: active efficiency. Use them to compare chips, not to
  predict your product.
- Datasheet sleep currents are typical, at 25 C and often at the lowest voltage, with
  everything else off. Add: RTC oscillator, RAM retention, brown-out detector, wake-pin
  pull-ups, the regulator and the rest of the board. Use the **maximum** value at your highest
  temperature for the worst case.
- Active current per MHz depends on supply voltage, flash wait states, and whether an internal
  DC-DC converter is used (often half the current of the LDO mode).

## 7. Alarm and safety products with batteries

Product standards for alarms set battery and low-battery rules that come before energy
saving, for example:

- Smoke alarms: EN 14604 (Europe) and UL 217 (US) require a low-battery warning that lasts for
  a defined time before the battery can no longer power the alarm (UL 217: at least 7 days of
  audible warning); check the clause for the battery life and test conditions.
- Fire detection with radio links: EN 54-25 (radio components) covers battery life and
  battery-fault signalling.
- Gas, CO and other detectors have similar rules (EN 50291 for CO alarms, UL 2034).

Design rules: the alarm path wakes the device at once from any sleep state; the low-battery
warning is based on a measurement under load (not the resting voltage); and the energy for the
whole warning period is in the budget.

## 8. Where to get the documents

- EU regulations: eur-lex.europa.eu (free); the European Commission's energy-efficient
  products pages explain the standby rules.
- IEC standards: webstore.iec.ch (paid); BIS standards for India: standardsbis.bsbedge.com and
  the BIS CRS portal (crsbis.in).
- UN Manual of Tests and Criteria: unece.org (free).
- EEMBC ULPMark scores: eembc.org.
- Bluetooth Core Specification: bluetooth.com (free); 3GPP specifications: 3gpp.org (free);
  LoRaWAN specifications: lora-alliance.org (free).
- ETSI EN 300 220: etsi.org (free); ERC Recommendation 70-03: docdb.cept.org (free).
