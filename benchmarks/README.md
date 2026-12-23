# Tucano 2.0.1 · Benchmark

[Galeria](https://novaisdsgn.github.io/upscale/#comparar) · [English gallery](https://novaisdsgn.github.io/upscale/en.html#comparar) · [JSON](results.json) · [Script](run.py) · [PNG](../docs/samples)

**2026-12-23 · Windows 11 Pro 10.0.22631 · NVIDIA GeForce GT 1030 · Python 3.11**

| Modo / Mode | Entrada / Input | Mediana / Median | PSNR RGB | Bicúbica / Bicubic |
|---|---:|---:|---:|---:|
| Fast 2× | 540 × 480 | 3.051 s | 38.77 dB | 35.38 dB |
| Normal 2× | 540 × 480 | 28.016 s | 38.55 dB | 35.38 dB |
| Fast 3× | 360 × 320 | 2.329 s | 34.73 dB | 32.44 dB |
| Normal 3× | 360 × 320 | 15.168 s | 33.66 dB | 32.44 dB |

## Português

Nesta ilustração, o modo rápido obteve o menor tempo e a maior PSNR em cada escala. A entrada de 3× tem menos pixels. Os tempos de 2× e 3× representam trabalhos de tamanhos diferentes. Uma única placa e uma ilustração não permitem prever o resultado em fotografias, textos ou outras máquinas.

Reduzimos a [referência](../docs/original.png) de 1080 × 960 com Lanczos e medimos a reconstrução no tamanho original. O modo rápido usa realesr-animevideov3 e o normal usa realesrgan-x4plus. Cada combinação começa com um perfil temporário, uma execução de aquecimento descartada e três execuções cronometradas. A duração inclui abertura da CLI, leitura, processamento e gravação. Outros processos do computador podem afetar os tempos.

A PSNR usa os canais RGB de 8 bits de todos os pixels, sem recorte. Calculamos `10 log10(255² / erro quadrático médio)` contra a referência. A última coluna usa a interpolação bicúbica do Pillow no lugar do Tucano. A galeria exibe a primeira saída medida e a entrada dimensionada pelo navegador. Maior PSNR indica menor erro de pixels e pode divergir da preferência visual.

## English

Fast mode had the shortest median time and highest PSNR at each scale on this illustration. The 3× input has fewer pixels, so the two scales represent different workloads. One GPU and one illustration cannot predict results for photos, text or other hardware.

We reduced the 1080 × 960 [reference](../docs/original.png) with Lanczos, then measured reconstruction at the original size. Fast uses realesr-animevideov3 and normal uses realesrgan-x4plus. Each combination starts with a fresh temporary profile, one discarded warm-up and three timed runs. Wall time includes CLI startup, input, processing and output. Other workloads can affect timing.

PSNR uses all 8-bit RGB channels without cropping. We compute `10 log10(255² / mean squared error)` against the reference. The last column uses Pillow bicubic interpolation in place of Tucano. The gallery shows the first measured output and the input sized by the browser. Higher PSNR means lower pixel error and can differ from visual preference.

## Reprodução / Reproduction

Na raiz do repositório, com o motor do Tucano instalado, execute no PowerShell. Ajuste o caminho da CLI se necessário. Use uma pasta de saída nova ou omita `--export` para imprimir apenas o JSON.

From the repository root with the engine installed, run in PowerShell. Adjust the CLI path if necessary. Choose a new output directory or omit `--export` to print JSON only.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install Pillow==13.0.0 numpy==2.3.5
.\.venv\Scripts\python.exe benchmarks/run.py "$env:LOCALAPPDATA\Programs\TucanoUpscale\UpscaleCLI.exe" --export .venv/samples
```

[Enviar seu teste / Share your results](https://github.com/novaisdsgn/upscale/issues/new/choose)
