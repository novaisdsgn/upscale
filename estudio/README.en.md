# Tucano 2.0.1 for Windows

[Português](README.md) · [Automation](Automation.md) · [Download](https://github.com/novaisdsgn/upscale/releases/tag/v2.0.1)

## Release notes

If setup for 2.0.0 stopped at “Não foi possível importar os dados”, close setup and Tucano. Run the 2.0.1 installer normally. Keep your history and existing installation.

- When both installation and profile confirm a completed migration, setup skips the import.
- Pending conversions run before directories are switched. Setup distinguishes access failures, missing files and database read errors.
- Setup retries brief Windows locks during the switch. A separate Estúdio Beta 2 installation stops the upgrade to protect both profiles.

## Build

The current Rust code lives in `estudio` on main. The source ZIP for 2.0.1 contains the app directory only. The repository preserves the previous version in `legado-1.x`.

Use stable Rust for `x86_64-pc-windows-gnu`, MinGW with windres and PowerShell 7. In this directory run `./Compilar.ps1`. Run `./UpscaleCLI.exe prepare-engine` online, then `./tucano.exe`. This standalone build uses a separate profile. Setup uses the name Upscale.exe to preserve existing shortcuts.

## Installer tests

Use Python 3.11+ and the official nsis-3.13.zip for packaging. The installed app runs without Python.

1. Make an empty working directory whose name starts with `migracao4`. Place the NSIS ZIP there as `nsis-official.zip`. The script checks its SHA-256 digest.
2. Create a `pkg` subdirectory containing only tucano.exe renamed to Upscale.exe, UpscaleCLI.exe, WebView2Loader.dll, hashes.json, Automacao.md and licenses.
3. Run `python release/proof.py` with the absolute working directory as the argument. Use testTrue.exe for the isolated destination. The production installer is testFalse.exe.
4. Run `python release/test_upgrade.py` with the same path. This test uses the isolated installer and needs internet access to fetch the engine.

For interactive wizard tests install pywin32 and append `--normal` to the last command. Use a fresh directory per run. Removal runs silently.

Application design and integration by Léo Novais. Original code under MIT. See [component licenses](licenses).
