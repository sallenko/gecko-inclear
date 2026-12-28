# Gecko in.clear for Home Assistant

Shows in.clear (bromine) and heater values that the [Gecko integration](https://github.com/gazoodle/gecko-home-assistant) already receives from the spa but does not display.

It can also change the maintenance and boost levels, start and stop a boost, and start the salt measurement. Every change is read back from the spa, and reported as an error if the spa did not take it.

## Sensors

Bromide salt, the latest measured salt level and when it was measured, maintenance level, boost level and duration, cell current, generating bromine, in.clear flow and flow error, heater temperature, heater flow, filtration and economy times, and a warning when the Gecko integration shows old values.

## Controls

Two filtration passes in the active Water Care mode can be added, moved and removed. A pass that is turned off is removed from the spa, but its times are remembered. Passes that would overlap are refused. Maintenance level (1-20), boost level (1-8), boost on/off, and measure salt. A boost is refused when in.clear is off or the salt level is out of range. Nothing is changed unless you ask for it.

## Requirements

- The Gecko integration (written for 0.1.36 with geckolib 1.0.20)
- An inYT spa pack with log version 61, and in.clear with config 2 and status 3

Other hardware is refused rather than guessed at.

## Install

1. HACS: add this repository as a custom repository of type Integration, then download it.
2. Restart Home Assistant.
3. Settings > Devices & services > Add integration > Gecko in.clear.

This is an unofficial project, not made by Gecko Alliance. Always check the water with a test strip before bathing.
