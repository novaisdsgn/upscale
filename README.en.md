<img src="docs/marca.svg" width="60" alt="">

# Tucano · Windows

[Português](README.md) · **English**

Upscale one image or a folder of images **2× or 3×**. Tucano runs Real-ESRGAN on your PC and keeps your originals intact. It accepts JPG, PNG and WebP.

[Download for Windows](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Setup.exe) · [Interactive gallery](https://novaisdsgn.github.io/upscale/en.html#comparar) · [Release notes](estudio/README.en.md) · [Release source](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Fontes.zip)

[<img src="docs/original.png" width="420" alt="The illustration used in the upscaling benchmark">](https://novaisdsgn.github.io/upscale/en.html#comparar)

## Your first image

1. Use Windows 10 or 11 x64, WebView2 and a Vulkan GPU. The installer is unsigned. Compare the [SHA-256 digest](https://github.com/novaisdsgn/upscale/releases/latest/download/SHA256SUMS.txt) with `Get-FileHash .\Tucano-Setup.exe` in PowerShell.
2. Run setup online to download the engine. You can upscale offline afterwards.
3. The app interface is in Portuguese. Drop images from one folder onto the window. Choose a scale and click **Ampliar**. Look for the copies in `upscaled` next to your originals. Check details, faces and lettering before printing.

For fast 3× processing of a single image, enable the image menu during setup and right-click → **Tucano Flash**. This shortcut saves the copy beside the original. On Windows 11, choose **Show more options**.

Upgrading from version 1? Finish the queue and close the app. The main installation imports existing data. A separate Beta 2 installation blocks automatic upgrades to protect both profiles. [Installation and FAQ](https://novaisdsgn.github.io/upscale/en.html#requisitos).

## Results and privacy

Compare [four outputs](https://novaisdsgn.github.io/upscale/en.html#comparar) with their inputs and inspect [timings, fidelity and raw data](benchmarks/README.md). The results cover one illustration on one GPU. Help expand coverage by [sharing your GPU results](https://github.com/novaisdsgn/upscale/issues/new/choose).

Upscaling runs on the device. The app checks GitHub for updates. The optional prompt queue stores text locally without encryption. Connecting to Flow involves an external service. [Legal notice](https://novaisdsgn.github.io/upscale/en.html#aviso).

## For developers

- [Build and test](estudio/README.en.md) · [CLI automation](estudio/Automation.md) · [Contributor guide](CONTRIBUTING.en.md)
- [How we use Codex](MAINTENANCE.md) · [Current Rust source](estudio) · [Legacy version](legado-1.x)

Application design and integration by Léo Novais. Tucano’s own code uses the [MIT license](LICENSE). See [third-party notices](estudio/licenses).
