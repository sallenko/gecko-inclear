# Gecko in.clear for Home Assistant

Shows in.clear (bromine) and heater values that the [Gecko integration](https://github.com/gazoodle/gecko-home-assistant) already receives from the spa but does not display.

**Read only.** It sends nothing to the spa.

## Sensors

Bromide salt, maintenance level, boost level and duration, cell current, generating bromine, in.clear flow and flow error, heater temperature, heater flow, filtration and economy times, and a warning when the Gecko integration shows old values.

## Requirements

- The Gecko integration (written for 0.1.36 with geckolib 1.0.20)
- An inYT spa pack with log version 61, and in.clear with config 2 and status 3

Other hardware is refused rather than guessed at.

## Install

1. HACS: add this repository as a custom repository of type Integration, then download it.
2. Restart Home Assistant.
3. Settings > Devices & services > Add integration > Gecko in.clear.

This is an unofficial project, not made by Gecko Alliance. Always check the water with a test strip before bathing.
