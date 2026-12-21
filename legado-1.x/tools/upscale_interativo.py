"""Ferramenta interativa local de upscale (2x ou 3x) com seletor moderno de pastas do Windows.
Roda 100% local (0 tokens) via Real-ESRGAN NCNN Vulkan.
"""
from __future__ import annotations

import os
import upscale_adaptativo as gpu
import sys
import temporarios
import win32file
import time
from pathlib import Path

from PIL import Image, ImageChops

MOTOR_DIR = Path(__file__).resolve().parent / 'motor'
REALESRGAN_EXE = MOTOR_DIR / "realesrgan-ncnn-vulkan.exe"
MODELS_DIR = REALESRGAN_EXE.parent / "models"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def pick_images_modern() -> list[Path]:
    """Abre o seletor moderno mostrando as imagens (PNG/JPG/WEBP) para selecionar 1, varias ou todas (Ctrl+A)."""
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        selected = filedialog.askopenfilenames(
            title="Selecione as imagens para Upscale (use Ctrl+A para todas da pasta)",
            filetypes=[
                ("Imagens (PNG, JPG, WEBP)", "*.png;*.jpg;*.jpeg;*.webp"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        return [Path(p) for p in selected if Path(p).is_file()]
    finally:
        root.destroy()


def _restore_tones(source: Image.Image, prediction: Image.Image) -> Image.Image:
    """Correct low-frequency drift without sharpening or another AI pass.

    Estimate the model's color error on the source grid. A small contribution
    from Lanczos keeps thin lines from hardening. Process strips to limit RAM.
    The source must be opaque and in the same RGB space as the prediction.
    """
    lanczos = Image.Resampling.LANCZOS
    if source.mode != "RGB":
        source = source.convert("RGB")
    if prediction.mode != "RGB":
        prediction = prediction.convert("RGB")
    reduced = prediction.resize(source.size, lanczos)
    residual = ImageChops.subtract(source, reduced, scale=1, offset=128)
    del reduced
    width, height = prediction.size
    scale = height // source.height
    if (width, height) != (source.width * scale, source.height * scale) or scale not in (2, 3):
        return prediction
    # Four source rows of overlap cover the Lanczos and bicubic kernels.
    for y in range(0, source.height, 128):
        end = min(y + 128, source.height)
        start, stop = max(0, y - 4), min(source.height, end + 4)
        box = (0, start, source.width, stop)
        region = (0, y * scale, width, end * scale)
        size = (width, (stop - start) * scale)
        inner = (0, (y - start) * scale, width, (end - start) * scale)
        correction = residual.crop(box).resize(size, Image.Resampling.BICUBIC).crop(inner)
        corrected = ImageChops.add(prediction.crop(region), correction, 1, -128)
        baseline = source.crop(box).resize(size, lanczos).crop(inner)
        prediction.paste(Image.blend(baseline, corrected, 0.75), region)
    return prediction


def validar_local(p, *, entrada=False):
    if (not p.is_absolute() or len(p.drive) != 2 or ':' in str(p)[2:]
            or p.is_reserved() or (not entrada and p.suffix.lower() not in IMAGE_EXTS)
            or win32file.GetDriveType(p.anchor) == 4 or p.is_symlink()):
        raise ValueError('Selecione uma imagem local.')
    real = p.parent.resolve(strict=True)
    if len(real.drive) != 2 or win32file.GetDriveType(real.anchor) == 4:
        raise ValueError('Pasta de rede não permitida.')


def identidade(p):
    st = p.stat()
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns


def pasta_copias(pasta):
    saida = pasta / 'upscaled'
    saida.mkdir(exist_ok=True)
    if temporarios.redirecionado(saida) or saida.resolve() != pasta.resolve() / 'upscaled':
        raise OSError('Destino redirecionado.')
    return saida


def upscale_one(src: Path, dest: Path, scale: float, *, fast: bool = False, informar=print, economico=False) -> tuple[bool, str]:
    if scale not in (2,3) or type(fast) is not bool:
        raise ValueError('Opções inválidas.')
    validar_local(src, entrada=True)
    validar_local(dest)
    if dest != src and dest.parent != src.parent and dest.parent != pasta_copias(src.parent):
        raise ValueError('Destino inválido.')
    original_id = identidade(src)
    with Image.open(src, formats=('JPEG','PNG','WEBP')) as im:
        if getattr(im,'is_animated',False):
            raise ValueError('Imagem animada')
        if im.format != ('JPEG' if dest.suffix.lower() in ('.jpg','.jpeg') else dest.suffix[1:].upper()):
            raise ValueError('Imagem alterada')
        ow, oh = im.size
        has_alpha = "A" in im.getbands() or ("transparency" in im.info)
        restore = not has_alpha and im.mode in ("RGB", "L")
        profile = im.info.get("icc_profile") if im.mode in ("RGB", "RGBA") else None
        save_options = {"icc_profile": profile} if profile else {}

    config = gpu.Motor(REALESRGAN_EXE, MODELS_DIR, fast, int(scale) if fast else 4)
    with gpu.exclusivo(gpu.pasta()), temporarios.sessao(dest.parent, "motor") as td:
        tmp_png = Path(td) / "previsao.png"
        if ow*oh*config.escala**2 > 2*Image.MAX_IMAGE_PIXELS:
            raise ValueError("Imagem grande demais")
        gpu.processar(config, src, tmp_png, (ow, oh), informar, **({'economico': True} if economico else {}))
        informar('Salvando…')
        gpu.recursos((ow, oh), config.escala, dest.parent)
        with Image.open(tmp_png, formats=('PNG',)) as up:
            up.load()
            tw = max(1, round(ow * scale))
            th = max(1, round(oh * scale))
            final_im = up.resize((tw, th), Image.Resampling.LANCZOS) if up.size != (tw, th) else up
            if restore:
                with Image.open(src, formats=('JPEG','PNG','WEBP')) as original:
                    if original.size != (ow, oh):
                        return False, "Imagem alterada durante a ampliação."
                    final_im = _restore_tones(original, final_im)
            tmp_final = Path(td) / f"out{dest.suffix}"
            ext = dest.suffix.lower()
            if ext in (".jpg", ".jpeg"):
                if final_im.mode != "RGB":
                    final_im = final_im.convert("RGB")
                final_im.save(tmp_final, format="JPEG", quality=95, subsampling=0, **save_options)
            elif ext == ".webp":
                final_im.save(tmp_final, format="WEBP", quality=95, **save_options)
            else:
                if not has_alpha and final_im.mode == "RGBA":
                    final_im = final_im.convert("RGB")
                final_im.save(tmp_final, format="PNG", **save_options)
            with Image.open(tmp_final) as pronta:
                if pronta.size != (tw, th):
                    return False, "Tamanho de saída inválido"
                pronta.load()
            if src.is_symlink() or identidade(src) != original_id:
                return False, "Imagem alterada"
            if dest == src:
                os.replace(tmp_final, dest)
            else:
                # No Windows, rename recusa um arquivo criado por outra janela.
                os.rename(tmp_final, dest)
            return True, f"{ow}x{oh} -> {tw}x{th}"


def main() -> int:
    print("============================================================")
    print("  UPSCALE LOCAL AUTOMATICO (GPU Vulkan - 0 Tokens)")
    print("============================================================\n")

    if not REALESRGAN_EXE.is_file():
        print(f"ERRO: Executavel nao encontrado em:\n  {REALESRGAN_EXE}")
        input("\nPressione ENTER para sair...")
        return 1

    print("Abrindo seletor de imagens (selecione 1, varias ou Ctrl+A para todas)...")
    images = pick_images_modern()
    if not images:
        print("Nenhuma imagem selecionada. Cancelado.")
        return 0

    folder = images[0].parent
    print(f"\nPasta: {folder}")
    print(f"Arquivos selecionados ({len(images)}):\n")
    for idx, img in enumerate(images, start=1):
        try:
            with Image.open(img, formats=('JPEG','PNG','WEBP')) as im:
                dim = f"{im.width}x{im.height}"
        except Exception:
            dim = "erro ao ler"
        print(f"  [{idx:02d}] {img.name}  ({dim})")

    print("\nEscolha a escala do Upscale:")
    print("  [2] 2x")
    print("  [3] 3x (Padrao)")
    print("  [0] Cancelar")
    choice = input("\nDigite 2, 3 ou 0 [3]: ").strip() or "3"
    if choice == "0":
        print("Cancelado.")
        return 0
    if choice not in ("2", "3"):
        print("Opcao invalida. Usando 3x.")
        scale = 3.0
    else:
        scale = float(choice)

    print("\nModelo de ampliacao:")
    print("  [1] Rapido - IA leve para artes e ilustracoes (Padrao)")
    print("  [2] Original - IA mais pesada para fotos e texturas")
    fast = input("Digite 1 ou 2 [1]: ").strip() != "2"

    print("\nComo deseja salvar?")
    print("  [1] Sobrescrever os arquivos originais na mesma pasta")
    print("  [2] Salvar em subpasta 'upscaled' (Padrao)")
    overwrite = input("\nDigite 1 ou 2 [2]: ").strip() == "1"
    if overwrite and input("Confirmar substituicao dos originais? [s/N] ").lower().strip() != "s":
        return 0
    out_dir = folder if overwrite else pasta_copias(folder)

    print(f"\nIniciando upscale {int(scale)}x em {len(images)} arquivo(s)...\n")
    ok_count = 0
    t_all = time.monotonic()
    for idx, src in enumerate(images, start=1):
        t0 = time.monotonic()
        dest = src if overwrite else (out_dir / src.name)
        print(f"({idx}/{len(images)}) Processando {src.name}...", end=" ", flush=True)
        try:
            with Image.open(src,formats=('JPEG','PNG','WEBP')) as im:
                ext = {'JPEG':'.jpg','PNG':'.png','WEBP':'.webp'}[im.format]
            if src.suffix.lower()!=ext and not (ext=='.jpg' and src.suffix.lower()=='.jpeg'):
                dest=dest.with_suffix(ext)
            ok, info = upscale_one(src, dest, scale=scale, fast=fast)
        except gpu.Pausa as erro:
            print(f"Ampliação interrompida: {erro}.")
            return 1
        except (ValueError,OSError,Image.DecompressionBombError):
            ok, info = False, "Confira arquivo, permissões e destino já existente"
        dt = time.monotonic() - t0
        if ok:
            ok_count += 1
            print(f"OK ({info}) em {dt:.1f}s")
        else:
            print(f"ERRO: {info}")

    total_dt = time.monotonic() - t_all
    print(f"\nConcluido: {ok_count}/{len(images)} imagens ampliadas em {total_dt:.1f}s.")
    print(f"Pasta de saida: {out_dir}")
    input("\nPressione ENTER para fechar...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
