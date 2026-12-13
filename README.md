# Gree Versati 3 Local (Home Assistant)

Custom Home Assistant integration for local control and monitoring of a Gree Versati 3 air-to-water heat pump over the LAN. It talks to the unit directly using the device's UDP JSON protocol: no cloud account, no Gree+ app and no extra hardware needed.

With it you can switch the heat pump on and off, change the operating mode and setpoints, follow the actual water temperatures, and see when the unit is defrosting or running its electric heaters, all from Home Assistant dashboards, history graphs and automations.

This repository is a fork of [`sarunasr/ha-gree-versati3`](https://github.com/sarunasr/ha-gree-versati3), extended with live temperature readings, run-state sensors and more controls. All parameters below were verified on a real Versati III unit.

The protocol handling is inspired by behavior observed in [`tomikaa87/gree-remote`](https://github.com/tomikaa87/gree-remote), but implemented from scratch without vendoring or subprocess calls.

## Features

### Control

| Entity | Type | Protocol key |
|---|---|---|
| Power | switch | `Pow` |
| Mode (Heat, Cool, Hot water, Heat + hot water, Cool + hot water) | select | `Mod` |
| Quiet mode | switch | `Quiet` |
| Fast hot water | switch | `FastHtWter` |
| Heating water outlet setpoint (20–60 °C) | number | `HeWatOutTemSet` |
| Cooling water outlet setpoint (5–25 °C) | number | `CoWatOutTemSet` |
| Water tank (DHW) setpoint (20–60 °C) | number | `WatBoxTemSet` |

Switches update their state right away after toggling.

### Temperatures

| Entity | Protocol keys |
|---|---|
| Water tank temperature | `WatBoxTemHi` / `WatBoxTemLo` |
| Water inlet temperature (plate exchanger) | `AllInWatTemHi` / `AllInWatTemLo` |
| Water outlet temperature (plate exchanger) | `AllOutWatTemHi` / `AllOutWatTemLo` |

The unit reports these as Hi/Lo pairs, decoded as `(Hi - 100) + Lo / 10` °C. They have a measurement state class, so long-term statistics and history graphs work out of the box.

### Operating states

On/off binary sensors, handy for history graphs and automations:

| Entity | Protocol key |
|---|---|
| System defrosting | `SyAnFroRunSta` |
| Tank heater | `WatBoxElcHeRunSta` |
| Backup heater 1 | `ElcHe1RunSta` |
| Backup heater 2 | `ElcHe2RunSta` |
| Antifreeze protection | `AnFrzzRunSta` |

### Diagnostic sensors

Raw values of the setpoints, mode, power, temperature unit (`TemUn`) and error code (`AllErr`).

### Services

- `gree_versati.get_params`: read any protocol key(s) from the unit and return the values as a service response.
- `gree_versati.set_param`: write a single protocol key.

These are useful for exploring keys that are not exposed as entities yet. The unit simply leaves unsupported keys out of its response, so you can test candidate key names safely with `get_params`. Other keys known to respond on a Versati III: `HepOutWatTemHi/Lo` (optional water sensor), `RmoHomTemHi/Lo` (room temperature sensor), `HeHomTemSet`, `CoHomTemSet`.

### General

- Local UDP communication, no cloud dependency
- AES `pack` payload support for both ECB and GCM devices (auto-detected)
- UI setup (config flow); polling every 30 s by default (configurable)
- Entities become unavailable when the unit does not return their parameter

## Install via HACS (Custom Repository)

1. Open HACS in Home Assistant.
2. Go to `Integrations`.
3. Open the menu (`⋮`) and choose `Custom repositories`.
4. Add this repository URL (`https://github.com/bsimonyi/ha-gree-versati3`) and category `Integration`.
5. Install `Gree Versati 3 Local` from HACS.
6. Restart Home Assistant.
7. Add integration: `Settings` -> `Devices & Services` -> `Add Integration` -> `Gree Versati 3 Local`.

## Configuration Fields

- `host`: Heat pump IP or hostname
- `port`: UDP port (default `7000`)
- `device_id`: Device identifier used by protocol envelope
- `key`: 16-byte AES key string
- `timeout`: UDP timeout in seconds (default `5`)

Options flow:
- `scan_interval`: Polling interval in seconds (default `30`)

## Notes

- The AES key must be exactly 16 bytes (UTF-8 byte length).
- The integration does not log the key.
- If a parameter is not returned by the device, corresponding entities are marked unavailable.

## Getting `device_id` and `key`

If you do not know the `device_id` and `key`, you can obtain them with `gree-remote`:

1. Clone the tool:

```bash
git clone https://github.com/tomikaa87/gree-remote
cd gree-remote
```

2. Search/bind to retrieve device credentials:

```bash
python3 PythonCLI/gree.py search -b <gree-ip>
```

The output should include the discovered device ID and bound key.

Note: in many networks, `-b` should be the subnet broadcast address (for example `192.168.1.255`), but some setups may work using the device IP directly.

3. Verify credentials by reading a known parameter:

```bash
python3 PythonCLI/gree.py -c <gree-ip> -i <id> -k <key> get HeWatOutTemSet
```

If this returns a value, use the same `host`, `device_id`, and `key` in this Home Assistant integration.

### Troubleshooting key retrieval

- Ensure your laptop/host and the heat pump are on the same subnet.
- Avoid guest Wi-Fi networks (client/AP isolation can block UDP device discovery).
- Try broadcast address for your subnet (for `/24`, usually `x.x.x.255`).
- If you have multiple interfaces (Ethernet + Wi-Fi), bind `gree.py` to the correct one:

```bash
python3 PythonCLI/gree.py --socket-interface <iface> search -b <broadcast_ip>
```

- If `search` fails but direct `get` works with known credentials, discovery traffic may be blocked while unicast traffic still works.

## Legal / Licensing Note

This repository is original MIT-licensed code.

Protocol behavior was implemented based on reverse engineering and public interoperability knowledge. No direct source copy from `gree-remote` is included.

You are responsible for complying with local laws, device warranties, and network/security policies when using reverse-engineered protocols.

## Development

Repository layout follows Home Assistant custom integration conventions with `custom_components/gree_versati`.
