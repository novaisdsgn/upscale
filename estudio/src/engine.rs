use image::{
    imageops::{
        self,
        FilterType::{CatmullRom, Lanczos3},
    },
    DynamicImage, ImageDecoder, ImageEncoder, ImageFormat, ImageReader, RgbImage,
};
use sha2::{Digest, Sha256};
use std::{
    fs::{self, File},
    io::{BufReader, BufWriter, Read, Write},
    os::windows::{ffi::OsStrExt, fs::OpenOptionsExt, io::AsRawHandle, process::CommandExt},
    path::{Path, PathBuf},
    process::{Command, Stdio},
    ptr, thread,
    time::{Duration, Instant},
};
use windows_sys::Win32::{
    Foundation::{CloseHandle, HANDLE},
    Storage::FileSystem::GetDiskFreeSpaceExW,
    System::{JobObjects::*, SystemInformation::*},
};
type Res<T> = Result<T, Box<dyn std::error::Error>>;
const MANIFEST: &str = r#"{"realesrgan-ncnn-vulkan.exe": "07e49f7cbb4ede01ae4dd4c399d3a7e5846e3d2085c3128eff881e55cb7b1a0c", "models/realesr-animevideov3-x2.bin": "548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d", "models/realesr-animevideov3-x2.param": "b88ff4f00ebf019a7fdac17fdd45a7fd3665d37509efc5baf2e4da2e24420a04", "models/realesr-animevideov3-x3.bin": "548a36f9c3f4ab8da56cd3b13badf23968bee207b396dad14d04b830e5f2ab2d", "models/realesr-animevideov3-x3.param": "d1a5755008791d09b57e3425fc9dd0bd26b00fdf79c606210bc0e693f8230881", "models/realesrgan-x4plus.bin": "713ee713b0353afaa27976f0563a64a5043bd70b9bd8936c2e26e25ebcdbcddf", "models/realesrgan-x4plus.param": "35330ececcea33b6c397a72548e788d5d53becee4734c50b7fada36e89f10a86"}"#;
const PROGRAM: &str = "realesrgan-ncnn-vulkan.exe";
const HIDDEN: u32 = 0x08004000;
const MIB: u64 = 1048576;

fn check(root: &Path, model: &str) -> Res<()> {
    let manifest: serde_json::Value = serde_json::from_str(MANIFEST)?;
    if root.is_symlink() || root.join("models").is_symlink() {
        return Err("Confira a instalação do motor".into());
    }
    for item in fs::read_dir(root)? {
        if item?
            .path()
            .extension()
            .is_some_and(|e| e.eq_ignore_ascii_case("dll"))
        {
            return Err("Confira a instalação do motor".into());
        }
    }
    for name in [
        PROGRAM.to_owned(),
        format!("models/{model}.param"),
        format!("models/{model}.bin"),
    ] {
        let file = root.join(&name);
        if !file.is_file() || file.is_symlink() {
            return Err("Motor ou modelo ausente".into());
        }
        let mut hash = Sha256::new();
        std::io::copy(&mut File::open(file)?, &mut hash)?;
        if manifest[&name].as_str() != Some(&format!("{:x}", hash.finalize())) {
            return Err("Confira a instalação do motor".into());
        }
    }
    Ok(())
}
fn ram() -> Res<u64> {
    unsafe {
        let mut status: MEMORYSTATUSEX = std::mem::zeroed();
        status.dwLength = std::mem::size_of_val(&status) as _;
        if GlobalMemoryStatusEx(&mut status) == 0 {
            return Err(std::io::Error::last_os_error().into());
        }
        Ok(status.ullAvailPhys)
    }
}
fn budget(path: &Path, pixels: u64) -> Res<()> {
    if ram()? < 1024 * MIB + pixels * 16 {
        return Err("Pouca memória RAM".into());
    }
    let wide: Vec<_> = path.as_os_str().encode_wide().chain([0]).collect();
    let mut free = 0;
    if unsafe { GetDiskFreeSpaceExW(wide.as_ptr(), &mut free, ptr::null_mut(), ptr::null_mut()) }
        == 0
    {
        return Err(std::io::Error::last_os_error().into());
    }
    if free < 128 * MIB + 9 * pixels {
        return Err("Pouco espaço em disco".into());
    }
    Ok(())
}
fn nvidia() -> Option<String> {
    let mut path = [0u16; 512];
    let n = unsafe { GetSystemDirectoryW(path.as_mut_ptr(), 512) } as usize;
    if n == 0 || n >= 512 {
        return None;
    }
    let exe = PathBuf::from(String::from_utf16(&path[..n]).ok()?).join("nvidia-smi.exe");
    if !exe.is_file() {
        return None;
    }
    let mut proc = Command::new(exe)
        .args([
            "--query-gpu=memory.free,temperature.gpu,uuid,driver_version",
            "--format=csv,noheader,nounits",
        ])
        .creation_flags(HIDDEN)
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .ok()?;
    let start = Instant::now();
    loop {
        match proc.try_wait() {
            Ok(Some(status)) if status.success() => break,
            Ok(None) if start.elapsed().as_secs() < 3 => thread::sleep(Duration::from_millis(25)),
            _ => {
                let _ = proc.kill();
                let _ = proc.wait();
                return None;
            }
        }
    }
    let mut text = String::new();
    proc.stdout.take()?.read_to_string(&mut text).ok()?;
    (text.lines().count() == 1).then_some(text)
}
fn hardware() -> Res<(Option<u64>, String)> {
    let text = nvidia().unwrap_or_default();
    let mut parts = text.trim().split(',').map(str::trim);
    let free = parts.next().and_then(|s| s.parse().ok());
    if parts
        .next()
        .and_then(|s| s.parse::<u32>().ok())
        .unwrap_or(0)
        >= 85
    {
        return Err("Aguarde a GPU esfriar".into());
    }
    let mut id = parts.collect::<Vec<_>>().join("-");
    if id.is_empty() {
        use windows_sys::Win32::Graphics::Gdi::{EnumDisplayDevicesW, DISPLAY_DEVICEW};
        for index in 0..32 {
            // The caller must initialize cb to the full structure size.
            let mut display: DISPLAY_DEVICEW = unsafe { std::mem::zeroed() };
            display.cb = std::mem::size_of_val(&display) as u32;
            if unsafe { EnumDisplayDevicesW(ptr::null(), index, &mut display, 0) } == 0 {
                break;
            }
            id.push_str(&String::from_utf16_lossy(&display.DeviceID));
            id.push_str(&String::from_utf16_lossy(&display.DeviceString));
        }
    }
    Ok((free, id))
}
fn tiles(free: Option<u64>, fast: bool, pixels: u64, low: bool) -> Res<Vec<u32>> {
    let mut v = match free {
        Some(0..=191) => return Err("Pouca memória de vídeo".into()),
        Some(192..=319) => vec![32],
        Some(320..=639) if fast => vec![96, 64, 32],
        Some(320..=639) => vec![64, 32],
        Some(640..=1099) => vec![128, 64, 32],
        Some(_) => vec![0, 128, 64, 32],
        None => vec![0, 64, 32],
    };
    if low || pixels >= 50_000_000 {
        v = vec![32]
    } else if pixels >= 25_000_000 {
        v.retain(|x| *x > 0 && *x <= 64)
    }
    Ok(v)
}
struct Job(HANDLE);
impl Drop for Job {
    fn drop(&mut self) {
        unsafe {
            CloseHandle(self.0);
        }
    }
}
impl Job {
    fn new() -> Res<Self> {
        unsafe {
            let job = CreateJobObjectW(ptr::null(), ptr::null());
            if job.is_null() {
                return Err(std::io::Error::last_os_error().into());
            }
            let guard = Self(job);
            let mut limits: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
            limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
            if SetInformationJobObject(
                job,
                JobObjectExtendedLimitInformation,
                (&limits as *const JOBOBJECT_EXTENDED_LIMIT_INFORMATION).cast(),
                std::mem::size_of_val(&limits) as _,
            ) == 0
            {
                return Err(std::io::Error::last_os_error().into());
            }
            Ok(guard)
        }
    }
}
struct Motor<'a> {
    dir: PathBuf,
    scale: u32,
    model: &'static str,
    progress: &'a dyn Fn(&str),
}
impl Motor<'_> {
    fn process(&self, input: &Path, out: &Path, tile: u32, limit: f64, test: bool) -> Res<bool> {
        if out.exists() {
            fs::remove_file(out)?
        }
        let job = Job::new()?;
        let mut proc = Command::new(self.dir.join(PROGRAM))
            .current_dir(&self.dir)
            .creation_flags(HIDDEN)
            .arg("-i")
            .arg(input)
            .arg("-o")
            .arg(out)
            .args([
                "-n",
                self.model,
                "-s",
                &self.scale.to_string(),
                "-m",
                "models",
                "-t",
                &tile.to_string(),
                "-j",
                "1:1:1",
                "-f",
                "png",
            ])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::piped())
            .spawn()?;
        if unsafe { AssignProcessToJobObject(job.0, proc.as_raw_handle()) } == 0 {
            let _ = proc.kill();
            let _ = proc.wait();
            return Err("Falha ao proteger o motor".into());
        }
        let mut stderr = proc.stderr.take().unwrap();
        let (tx, rx) = std::sync::mpsc::channel();
        thread::spawn(move || {
            let mut buf = [0; 1024];
            let mut number = String::new();
            while let Ok(count) = stderr.read(&mut buf) {
                if count == 0 {
                    break;
                }
                let mut perc = None;
                for &c in &buf[..count] {
                    if c.is_ascii_digit() || c == b'.' {
                        if number.len() < 12 {
                            number.push(c as char)
                        }
                    } else {
                        if c == b'%' {
                            perc = number.parse::<f32>().ok()
                        }
                        number.clear()
                    }
                }
                if tx.send(perc).is_err() {
                    break;
                }
            }
        });
        let start = Instant::now();
        let mut last = start;
        let mut temp = start;
        loop {
            if let Some(status) = proc.try_wait()? {
                return Ok(status.success() && out.is_file());
            }
            for item in rx.try_iter() {
                last = Instant::now();
                if !test {
                    if let Some(n) = item {
                        (self.progress)(&format!("{}%", (n as u32).min(99)))
                    }
                }
            }
            if ram()? < 512 * MIB {
                return Err("Pouca memória RAM".into());
            }
            if start.elapsed().as_secs_f64() > limit || last.elapsed().as_secs() > 90 {
                return Err("Tempo limite da GPU".into());
            }
            if temp.elapsed().as_secs() > 15 {
                hardware()?;
                temp = Instant::now()
            }
            thread::sleep(Duration::from_millis(100));
        }
    }
}

fn tones(src: &RgbImage, pred: &mut RgbImage, s: u32) {
    let (w, h) = src.dimensions();
    let mut residual = crate::scan::resize(pred, w, h);
    for (r, &v) in residual.as_mut().iter_mut().zip(src.as_raw()) {
        *r = (128 + v as i16 - *r as i16).clamp(0, 255) as u8;
    }
    let stride = w as usize * s as usize * 3;
    for y in (0..h).step_by(128) {
        let end = (y + 128).min(h);
        let top = y.saturating_sub(4);
        let height = (end + 4).min(h) - top;
        let stretch = |im: &RgbImage, f| {
            imageops::resize(
                &*imageops::crop_imm(im, 0, top, w, height),
                w * s,
                height * s,
                f,
            )
        };
        let delta = stretch(&residual, CatmullRom);
        let base = stretch(src, Lanczos3);
        let start = (y - top) as usize * s as usize * stride;
        let row = s as usize * stride;
        for ((p, &d), &b) in pred.as_mut()[y as usize * row..end as usize * row]
            .iter_mut()
            .zip(&delta.as_raw()[start..])
            .zip(&base.as_raw()[start..])
        {
            let corrected = (*p as i16 + d as i16 - 128).clamp(0, 255);
            *p = ((3 * corrected + b as i16) / 4) as u8;
        }
    }
}
fn save(im: &DynamicImage, dest: &Path, format: ImageFormat, profile: Option<Vec<u8>>) -> Res<()> {
    let mut out = BufWriter::new(File::create_new(dest)?);
    fn write(mut encoder: impl ImageEncoder, im: &DynamicImage, icc: Option<Vec<u8>>) -> Res<()> {
        if let Some(data) = icc {
            encoder.set_icc_profile(data)?
        }
        im.write_with_encoder(encoder)?;
        Ok(())
    }
    match format {
        ImageFormat::Jpeg => write(
            image::codecs::jpeg::JpegEncoder::new_with_quality(&mut out, 95),
            im,
            profile,
        )?,
        ImageFormat::Png => write(image::codecs::png::PngEncoder::new(&mut out), im, profile)?,
        ImageFormat::WebP => write(
            image::codecs::webp::WebPEncoder::new_lossless(&mut out),
            im,
            profile,
        )?,
        _ => return Err("Formato não suportado".into()),
    }
    out.flush()?;
    Ok(())
}

pub fn run(
    src: &Path,
    dest: &Path,
    scale: u32,
    fast: bool,
    economy: bool,
    progress: impl Fn(&str),
) -> Result<(u32, u32), String> {
    execute(src, dest, scale, fast, economy, &progress).map_err(|e| e.to_string())
}
fn execute(
    src: &Path,
    dest: &Path,
    scale: u32,
    fast: bool,
    economy: bool,
    progress: &dyn Fn(&str),
) -> Res<(u32, u32)> {
    if !matches!(scale, 2 | 3) || src.is_symlink() || !src.is_file() || dest.exists() {
        return Err("Opções inválidas".into());
    }
    let info = src.metadata()?;
    let reader = ImageReader::open(src)?.with_guessed_format()?;
    let format = reader.format().ok_or("Formato desconhecido")?;
    let input = || File::open(src).map(BufReader::new);
    match format {
        ImageFormat::Png => {
            if image::codecs::png::PngDecoder::new(input()?)?.is_apng()? {
                return Err("Imagem animada".into());
            }
        }
        ImageFormat::WebP => {
            if image::codecs::webp::WebPDecoder::new(input()?)?.has_animation() {
                return Err("Imagem animada".into());
            }
        }
        ImageFormat::Jpeg => (),
        _ => return Err("Formato não suportado".into()),
    }
    let mut decoder = reader.into_decoder()?;
    let (w, h) = decoder.dimensions();
    let n = if fast { scale } else { 4 };
    let area = w as u64 * h as u64;
    if area == 0 || area > 178_956_970 / (n * n) as u64 {
        return Err("Imagem grande demais".into());
    }
    let pixels = area * (n * n) as u64;
    let folder = dest.parent().ok_or("Destino inválido")?;
    let profile = crate::profile().join("gpu");
    fs::create_dir_all(&profile)?;
    let lock = profile.join("motor.lock");
    if lock.is_symlink() {
        return Err("Trava redirecionada".into());
    }
    let _lock = File::options()
        .write(true)
        .create(true)
        .truncate(false)
        .share_mode(0)
        .open(lock)
        .map_err(|_| "Upscale já em uso")?;
    let temp = tempfile::Builder::new()
        .prefix(".tucano-rust-")
        .tempdir_in(folder)?;
    let model = if fast {
        "realesr-animevideov3"
    } else {
        "realesrgan-x4plus"
    };
    let engine = Motor {
        dir: std::env::current_exe()?.parent().unwrap().join("motor"),
        scale: n,
        model,
        progress,
    };
    progress("Verificando a GPU…");
    let model_id = if fast {
        format!("{model}-x{scale}")
    } else {
        model.to_owned()
    };
    check(&engine.dir, &model_id)?;
    let mut low = economy;
    let (mut options, card) = loop {
        let attempt = || -> Res<_> {
            let (free, id) = hardware()?;
            let tiles = tiles(free, fast, pixels, low)?;
            budget(folder, pixels)?;
            Ok((tiles, id))
        };
        match attempt() {
            Ok(pair) => break pair,
            Err(e)
                if !low
                    && matches!(
                        e.to_string().as_str(),
                        "Pouca memória RAM" | "Pouca memória de vídeo" | "Aguarde a GPU esfriar"
                    ) =>
            {
                progress("Aguardando recursos…");
                thread::sleep(Duration::from_secs(2));
                low = true
            }
            Err(e) => return Err(e),
        }
    };
    let key = Sha256::digest(format!("{model_id}-{card}-{MANIFEST}"));
    let cache = profile.join(format!("{key:x}.json"));
    let read = || -> Option<(u32, f64, bool)> {
        if card.is_empty() || cache.is_symlink() || cache.metadata().ok()?.len() > 2048 {
            return None;
        }
        let v: (u32, f64, bool) = serde_json::from_slice(&fs::read(&cache).ok()?).ok()?;
        (matches!(v.0, 0 | 32 | 64 | 96 | 128) && v.1 > 0. && v.1 <= 45.).then_some(v)
    };
    let remember = |v: (u32, f64, bool)| -> Res<()> {
        if !low && pixels < 25_000_000 && !card.is_empty() {
            let mut temp = tempfile::NamedTempFile::new_in(&profile)?;
            serde_json::to_writer(&mut temp, &v)?;
            temp.persist(&cache)?;
        }
        Ok(())
    };
    let (last, secs, reduced) = if let Some(v) = read() {
        v
    } else {
        progress("Testando a GPU…");
        let test = temp.path().join("teste.png");
        let expected = temp.path().join("resposta.png");
        RgbImage::from_fn(96, 96, |_, y| image::Rgb([(255 * y / 95) as u8; 3])).save(&test)?;
        let mut valid = None;
        for &tile in &options {
            let start = Instant::now();
            if !engine.process(&test, &expected, tile, 45., true)? {
                continue;
            }
            if image::image_dimensions(&expected).ok() != Some((96 * n, 96 * n)) {
                continue;
            }
            let Ok(result) = image::open(&expected) else {
                continue;
            };
            let data = result.into_luma8();
            if data.as_raw().iter().max().unwrap() - data.as_raw().iter().min().unwrap() < 80 {
                continue;
            }
            valid = Some((
                tile,
                start.elapsed().as_secs_f64().max(0.01),
                tile != options[0],
            ));
            break;
        }
        let v = valid.ok_or("Falha no teste Vulkan")?;
        let _ = remember(v);
        v
    };
    if secs > 12. {
        options.retain(|&x| x > 0 && x <= 64)
    }
    if reduced && last > 0 {
        options.retain(|&x| x > 0 && x <= last)
    }
    let limit = (30. + secs * area as f64 / 9216. * 3.).clamp(90., 3600.);
    progress("Leitura");
    let icc = decoder.icc_profile()?;
    let alpha = decoder.color_type().has_alpha();
    let source = DynamicImage::from_decoder(decoder)?;
    let source = if alpha {
        DynamicImage::ImageRgba8(source.into_rgba8())
    } else {
        DynamicImage::ImageRgb8(source.into_rgb8())
    };
    let clean = temp.path().join("entrada.png");
    let pred = temp.path().join("previsao.png");
    source.save(&clean)?;
    drop(source);
    let mut done = false;
    for (i, &tile) in options.iter().enumerate() {
        progress(if i == 0 {
            "Ampliando…"
        } else {
            "Reduzindo a carga…"
        });
        if engine.process(&clean, &pred, tile, limit, false)?
            && image::image_dimensions(&pred).ok() == Some((w * n, h * n))
        {
            if i > 0 {
                let _ = remember((tile, secs, true));
            }
            done = true;
            break;
        }
    }
    if !done {
        return Err("Falha na ampliação".into());
    }
    progress("Salvando…");
    budget(folder, pixels)?;
    let (tw, th) = (w * scale, h * scale);
    let result = image::open(&pred)?;
    let result = if scale == n {
        result
    } else {
        match &result {
            DynamicImage::ImageRgb8(im) => DynamicImage::ImageRgb8(crate::scan::resize(im, tw, th)),
            DynamicImage::ImageRgba8(im) => {
                DynamicImage::ImageRgba8(crate::scan::resize(im, tw, th))
            }
            _ => result.resize_exact(tw, th, Lanczos3),
        }
    };
    // Only reload the lossless local copy when the Vulkan worker has exited.
    let source = image::open(&clean)?;
    if source.width() != w
        || source.height() != h
        || (alpha && source.as_rgba8().is_none())
        || (!alpha && source.as_rgb8().is_none())
    {
        return Err("Cópia temporária inválida".into());
    }
    let out = if alpha {
        let mut rgba = result.into_rgba8();
        if let Some(original) = source.as_rgba8() {
            let mask = image::GrayImage::from_fn(w, h, |x, y| image::Luma([original[(x, y)][3]]));
            let mask = crate::scan::resize(&mask, tw, th);
            for (p, &a) in rgba.pixels_mut().zip(mask.as_raw()) {
                p[3] = a
            }
        }
        DynamicImage::ImageRgba8(rgba)
    } else {
        let mut rgb = result.into_rgb8();
        tones(source.as_rgb8().unwrap(), &mut rgb, scale);
        DynamicImage::ImageRgb8(rgb)
    };
    let tmp = temp.path().join("out");
    save(&out, &tmp, format, icc)?;
    drop(out);
    drop(source);
    let decoded = ImageReader::open(&tmp)?.with_guessed_format()?.decode()?;
    if decoded.width() != tw || decoded.height() != th {
        return Err("Tamanho de saída inválido".into());
    }
    if src.is_symlink()
        || src.metadata()?.len() != info.len()
        || src.metadata()?.modified()? != info.modified()?
    {
        return Err("Imagem alterada".into());
    }
    fs::hard_link(&tmp, dest).or_else(|_| {
        let mut f = File::create_new(dest)?;
        if let Err(e) = std::io::copy(&mut File::open(&tmp)?, &mut f) {
            drop(f);
            let _ = fs::remove_file(dest);
            return Err(e);
        }
        Ok(())
    })?;
    Ok((tw, th))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn adaptive() {
        assert!(tiles(Some(191), true, 512, false).is_err());
        assert_eq!(tiles(None, true, 25_000_000, false).unwrap(), vec![64, 32]);
        assert_eq!(
            tiles(Some(1024), true, 50_000_000, false).unwrap(),
            vec![32]
        )
    }
    #[test]
    fn color() {
        let s = RgbImage::from_pixel(3, 153, image::Rgb([45, 128, 188]));
        let mut p = imageops::resize(&s, 9, 459, Lanczos3);
        let old = p.clone();
        tones(&s, &mut p, 3);
        assert_eq!(old, p)
    }
}

pub fn prepare() -> Result<(), String> {
    prepare_local().map_err(|e| e.to_string())
}

fn verify_all(dir: &Path) -> Res<()> {
    use std::os::windows::fs::MetadataExt;
    let hashes: std::collections::BTreeMap<String, String> = serde_json::from_str(MANIFEST)?;
    for sub in ["", "models"] {
        let path = if sub.is_empty() {
            dir.to_owned()
        } else {
            dir.join(sub)
        };
        if path.symlink_metadata()?.file_attributes() & 0x400 != 0 {
            return Err("Pasta do motor redirecionada".into());
        }
        for item in path.read_dir()? {
            let item = item?;
            if item.metadata()?.file_attributes() & 0x400 != 0 {
                return Err("Link inesperado no motor".into());
            }
            let file = item.path();
            let name = file.strip_prefix(dir)?.to_string_lossy().replace('\\', "/");
            if (name != "models" || !file.is_dir()) && !hashes.contains_key(&name) {
                return Err("Conjunto inesperado de arquivos do motor".into());
            }
        }
    }
    for model in [
        "realesr-animevideov3-x2",
        "realesr-animevideov3-x3",
        "realesrgan-x4plus",
    ] {
        check(dir, model)?
    }
    Ok(())
}

fn prepare_local() -> Res<()> {
    const URL:&str="https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip";
    const SHA: &str = "abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d";
    let base = std::env::current_exe()?.parent().unwrap().to_owned();
    let root = base.join("motor");
    if root.try_exists()? || root.is_symlink() {
        return verify_all(&root);
    }
    let mut system = [0u16; 512];
    let len = unsafe { GetSystemDirectoryW(system.as_mut_ptr(), 512) } as usize;
    if len == 0 || len >= 512 {
        return Err("Pasta do Windows indisponível".into());
    }
    let system = PathBuf::from(String::from_utf16(&system[..len])?);
    let temp = tempfile::Builder::new()
        .prefix(".tucano-preparar-")
        .tempdir_in(&base)?;
    let dir = temp.path();
    let command = |name: &str| {
        let mut cmd = Command::new(system.join(name));
        cmd.current_dir(dir)
            .creation_flags(HIDDEN)
            .stdin(Stdio::null())
            .stderr(Stdio::null());
        cmd
    };
    let archive = dir.join("motor.zip");
    let status = command("curl.exe")
        .args([
            "-q",
            "--fail",
            "--silent",
            "--location",
            "--proto",
            "=https",
            "--proto-redir",
            "=https",
            "--max-time",
            "60",
            "--max-filesize",
            "45474481",
            URL,
        ])
        .stdout(File::create_new(&archive)?)
        .status()?;
    if !status.success() || archive.metadata()?.len() > 45_474_481 {
        return Err("Falha ao baixar o motor oficial".into());
    }
    let mut hash = Sha256::new();
    std::io::copy(&mut File::open(&archive)?, &mut hash)?;
    if format!("{:x}", hash.finalize()) != SHA {
        return Err("Download divergente do motor oficial".into());
    }
    let list = command("tar.exe").args(["-tf", "motor.zip"]).output()?;
    if !list.status.success() {
        return Err("Não foi possível ler o pacote do motor".into());
    }
    let names = String::from_utf8(list.stdout)?;
    let hashes: std::collections::BTreeMap<String, String> = serde_json::from_str(MANIFEST)?;
    let stage = dir.join("motor");
    fs::create_dir(&stage)?;
    fs::create_dir(stage.join("models"))?;
    for name in hashes.keys() {
        let suffix = format!("/{name}");
        let mut found = names.lines().filter(|n| *n == name || n.ends_with(&suffix));
        let entry = found.next().ok_or("Modelo ausente no pacote")?;
        if found.next().is_some() {
            return Err("Entrada duplicada no pacote".into());
        }
        // Os nomes gravados vêm exclusivamente do manifesto local.
        let status = command("tar.exe")
            .args(["-xOf", "motor.zip", "--", entry])
            .stdout(File::create_new(stage.join(name))?)
            .status()?;
        if !status.success() {
            return Err("Falha ao extrair motor".into());
        }
    }
    verify_all(&stage)?;
    fs::rename(stage, root)?;
    Ok(())
}
