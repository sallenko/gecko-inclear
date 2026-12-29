# Gecko in.clear for Home Assistant

Adds the in.clear bromine system, heater values and filtration times to Home Assistant. It uses the connection that the [Gecko integration](https://github.com/gazoodle/gecko-home-assistant) already has to the spa.

Nothing in the spa changes unless you, or an automation of yours, ask for it. Every change is read back from the spa, and you get an error if the spa did not take it.

## What the spa offers, and what is included

The spa sends all of these values. [geckolib](https://github.com/gazoodle/geckolib), the library behind the Gecko integration, includes field lists for in.clear but does not load them, and the Gecko integration has no in.clear entities. This integration reads the values directly from the spa's data and adds them to Home Assistant.

- **Access:** *read* is a value you can only look at. *read + write* can also be changed.
- **Included:** ✅ this integration has it. ➖ it does not.

Fields marked ➖ have not been tested. Their meaning is taken from Gecko's field names.

### in.clear: status and faults

| Value | Access | Included |
|---|---|---|
| Bromide salt status: OK, getting low, too low, slightly high, too high | read | ✅ |
| Measured salt level, and when it was measured | read | ✅ |
| Salt measurement running | read | ✅ |
| Generating bromine | read | ✅ |
| Water flow through in.clear | read | ✅ |
| Flow error | read | ✅ |
| Low supply voltage | read | ✅ |
| Compatibility error | read | ✅ |

### in.clear: controls

| Value | Access | Included |
|---|---|---|
| Maintenance level | read + write | ✅ 1-20 |
| Boost level | read + write | ✅ 1-8 |
| Start and stop a boost | write | ✅ Start is refused if in.clear is off or the salt is too low or too high |
| Start a salt measurement | write | ✅ The spa ends it after 15 minutes |
| Stop a salt measurement | write | ➖ |
| in.clear on or off | read + write | ✅ read only. Turning it off would stop all bromine production |
| Length of each boost level | read + write | ✅ read only, for the chosen level |
| Highest allowed maintenance level | read + write | ➖ Factory setting |
| Highest cell current | read + write | ➖ Protects the cell |
| Flow and filtration rules, fault delay after a reset | read + write | ➖ Factory settings |

### in.clear: technical values

| Value | Access | Included |
|---|---|---|
| Cell current | read | ✅ |
| Amount left of the boost | read | ✅ Raw value, not minutes |
| Raw salt reading | read | ✅ Only meaningful during a measurement |
| Amount left of the daily maintenance | read | ➖ |
| Minutes remaining | read | ➖ Unclear what it counts |
| Needed, maintenance and boost current | read | ➖ |
| Supply voltage | read | ➖ |
| Power output (PWM) and cell polarity | read | ➖ |
| Number of resets, firmware version | read | ➖ |

### Filtration

| Value | Access | Included |
|---|---|---|
| Two filtration passes in the active Water Care mode: on, off, start and stop | read + write | ✅ Overlapping passes are refused. The times are remembered while a pass is off |
| All filtration times in the active Water Care mode | read | ✅ |
| Filtration hours per day | read | ✅ |
| Economy times | read + write | ✅ read only |
| Why filtration is suspended: user, over-temperature or fault | read | ➖ |

### Heater

| Value | Access | Included |
|---|---|---|
| Water temperature at the heater | read | ✅ |
| Water flow at the heater | read | ✅ Unknown while the heater is off, because the spa only checks it then |
| Flow check, no-flow retries, high limit, over-temperature | read | ➖ |
| Heater cooldown time, lowest and highest set temperature | read + write | ➖ Set by the spa maker |

### Other parts of the spa

| Value | Access | Included |
|---|---|---|
| Warning that the Gecko integration shows old values | read | ✅ Worked out by this integration |
| Minutes left of standby, pumps and light | read + write | ➖ |
| Time limits for pumps and light | read + write | ➖ Set by the spa maker |
| Hour of the spa clock | read | ➖ The minutes have not been found |
| Fuse, input current and output settings | read + write | ➖ Dangerous. A wrong value can damage the spa or cause a fire |

### Shown by the Gecko integration instead

Water temperature and set temperature, pumps, blower, waterfall, light, Water Care mode, standby, economy mode, lock mode, maintenance reminders, smart winter mode, spa pack error text and radio signal.

### Not in the spa's data

- **The bromine level in the water.** The spa measures salt, not bromine. Use a test strip.
- **pH, alkalinity and hardness.**

Missing something marked ➖? Open an issue.

## Boost times

Nominal times, read from the spa this was written for. A real boost can take longer.

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Hours | 1 | 2 | 4 | 6 | 8 | 12 | 16 | 20 |

## Requirements

- The Gecko integration (written for 0.1.36 with geckolib 1.0.20)
- An inYT spa pack with log version 61
- in.clear with config 2 and status 3

It has been tested on one spa. Other hardware is refused rather than guessed at.

## Install

1. HACS: add this repository as a custom repository of type Integration, then download it.
2. Restart Home Assistant.
3. Settings > Devices & services > Add integration > Gecko in.clear.

This is an unofficial project, not made by Gecko Alliance. Always check the water with a test strip before bathing.
