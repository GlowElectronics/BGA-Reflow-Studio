# BGA Reflow Studio

**Build, store and run thermal reflow profiles on BGA rework stations - with live temperature plotting and real controller feedback.**

![Version](https://img.shields.io/badge/version-1.2-2864e8)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%2F%2011%20x64-0e1726)
![.NET](https://img.shields.io/badge/.NET-10%20(WPF)-512bd4)
![Price](https://img.shields.io/badge/price-free-1f8a4c)

BGA Reflow Studio is a Windows desktop application for the **ACHI IR PRO SC**, **ACHI IR 6500** and other rework stations. It talks to the station's **PC410** temperature controller over a serial link - sending profile parameters, starting and stopping cycles, and charting the board temperature against the planned curve as they run.

![BGA Reflow Studio - the main window](docs/screenshot.png)

---

## Features

- **8-step heating recipes** - ramp rate, target temperature and dwell per step, plus holdback. Ten profile sets per file.
- **Live chart & pop-out** - watch the board temperature and set point against the planned curve, or pop the chart into its own window that keeps updating.
- **Profile library** - copy / paste, duplicate, rename, CSV export, and upload / download sets to and from the controller, with **Compare &amp; Start** to reconcile differences first.
- **Static or dynamic safety limits** - set the critical-temperature auto-stop and sound alarm as an absolute °C, or as an offset above the profile's peak.
- **Bottom-heater control** - manual power with temperature-staged thresholds that step the bottom power up as the board warms (the bottom heater is enabled via the PC410's OUT2 relay and regulated by its own REX-C100 controller).
- **Preferences** - one dialog for the serial-port settings, auto-connect on startup, chart/beep toggles, exit-confirmation and optional serial logging to file.
- **Built-in manual viewer** - the user manual and the one-page *PC410 Controller Setup* cheat sheet open in an in-app PDF viewer (zoom, fit-to-width, auto-fit on resize), so no external PDF application is required. The cheat sheet is also one click away from the Bottom Heater card.
- **Serial terminal** - a live view of the TX/RX hex traffic between the app and the controller, for setup and diagnosis.
- **Safety behaviours** - critical-temperature auto-stop, end-of-profile and set-point-zero auto-stop, an example-profile warning, a communication watchdog, USB-unplug detection, and an optional per-segment beep.

## Supported hardware

- ACHI **IR PRO SC** and **IR 6500** rework stations, and other stations using the **PC410** controller.
- A serial or USB-to-serial connection to the PC410 (default link: **9600 baud, 7 data bits, Even parity, 1 stop bit**).

## Download &amp; install

Grab the latest build from the **[Releases page](../../releases)**. Two options are provided:

| Build | Size | Needs .NET installed? |
|-------|------|-----------------------|
| **Self-contained** | ~63 MB zip | **No** — everything is bundled; unzip and run |
| **Framework-dependent** | ~7 MB zip | **Yes** — [.NET 10 Desktop Runtime](https://dotnet.microsoft.com/download/dotnet/10.0) (Windows prompts you to install it if it's missing) |

After unzipping, keep the `profiles\` and `manuals\` folders next to `BGAReflowStudio.exe`.

**Requirements:** Windows 10 or 11 (64-bit) and a serial / USB-to-serial link to the controller.

## Documentation

The full user manual and a one-page **PC410 Controller Setup** cheat sheet ship with the app in the `manuals\` folder and open in the **built-in PDF viewer** from **Help ▸ Manuals** (the cheat sheet is also on the Bottom Heater card) - no external PDF application needed. The PDFs are generated from `manual/make_manual.py` and `manual/make_cheatsheet.py`.

## Building from source

You'll need the **.NET 10 SDK**.

```bash
git clone https://github.com/GlowElectronics/BGA-Reflow-Studio.git
cd BGA-Reflow-Studio

dotnet build BGAReflowStudio.slnx          # build
dotnet run  --project BGAReflowStudio      # run the app
dotnet test BGAReflowStudio.slnx           # run the unit tests
```

### Project structure

| Path | Purpose |
|------|---------|
| `BGAReflowStudio/` | The WPF application (UI, protocol, models) |
| `BGAReflowStudio/Protocol/` | Serial framing, command encoding and response parsing for the PC410 |
| `BGAReflowStudio/Models/` | Thermal-profile model, reflow-curve builder, INI storage |
| `BGAReflowStudio.Tests/` | xUnit tests for the curve math, data model, INI storage and wire frames |
| `manual/` | The reportlab generators for the user-manual and PC410 cheat-sheet PDFs |
| `BGAReflowStudio.slnx` | Visual Studio solution |

## Safety

> **Disclaimer.** This software is provided **“as is”, and you use it entirely at your own risk.** Glow Electronics accepts no responsibility or liability for any loss, injury, or damage - to equipment, components, boards, or property - arising from its use or misuse. The software commands real heaters that reach soldering temperatures; **know your machine's capabilities and safe limits before using it, and supervise every cycle.**

## Support the project

BGA Reflow Studio is **free**. If it's useful and you'd like to support future development, you can buy me a coffee:

- ☕ Ko-fi - **https://ko-fi.com/glowelectronics**

## License

Released under the [MIT License](LICENSE) - free to use, modify and distribute.

---

© Glow Electronics - 🌐 **https://glowelectronics.net/** 
