mod meter;
use image::GenericImageView;
use std::{
    fs,
    os::windows::io::AsRawHandle,
    path::{Path, PathBuf},
    process::{Command, Stdio},
    thread,
    time::{Duration, Instant},
};
#[link(name = "kernel32")]
extern "system" {
    fn K32GetProcessMemoryInfo(process: *mut std::ffi::c_void, info: *mut usize, size: u32) -> i32;
}
fn measure(
    bin: &Path,
    folder: &Path,
    input: &Path,
    mode: &str,
    n: &str,
) -> Result<image::RgbImage, Box<dyn std::error::Error>> {
    fs::create_dir_all(folder.join("local"))?;
    let src = folder.join("amostra.png");
    fs::copy(input, &src)?;
    let t = Instant::now();
    let mut peak = 0;
    let mut meter = meter::Meter::new();
    let mut p = Command::new(bin)
        .current_dir(folder)
        .env("LOCALAPPDATA", folder.join("local"))
        .env("TEMP", folder)
        .env("TMP", folder)
        .args(["upscale", "--mode", mode, "--scale", n])
        .arg(src)
        .stdout(Stdio::piped())
        .spawn()?;
    loop {
        // PROCESS_MEMORY_COUNTERS on 64-bit Windows. PeakWorkingSetSize follows two DWORDs.
        meter.sample(p.id());
        let mut data = [0usize; 9];
        if unsafe { K32GetProcessMemoryInfo(p.as_raw_handle(), data.as_mut_ptr(), 72) } != 0 {
            peak = peak.max(data[1])
        }
        if p.try_wait()?.is_some() {
            break;
        }
        thread::sleep(Duration::from_millis(50));
    }
    let out = p.wait_with_output()?;
    if !out.status.success() {
        return Err(String::from_utf8_lossy(&out.stdout).into_owned().into());
    }
    println!(
        "{:.2} s, pico da CLI {:.1} MiB",
        t.elapsed().as_secs_f64(),
        peak as f64 / 1048576.
    );
    println!(
        "RAM conjunta estimada {:.1} MiB, vídeo dedicado {}",
        meter.ram as f64 / 1048576.,
        if meter.gpu > 0 {
            format!("{:.1} MiB", meter.gpu as f64 / 1048576.)
        } else {
            "sem leitura".into()
        }
    );
    let file = folder
        .join("upscaled")
        .read_dir()?
        .flatten()
        .find(|e| e.path().extension().is_some_and(|s| s == "png"))
        .ok_or("Nenhuma saída")?;
    Ok(image::open(file.path())?.to_rgb8())
}
fn run() -> Result<(), Box<dyn std::error::Error>> {
    let here = tucano::home();
    let old = here.parent().unwrap().join("Tucano-Rust/UpscaleCLI.exe");
    let new = here.join("UpscaleCLI.exe");
    let src = std::env::args_os()
        .nth(1)
        .map(PathBuf::from)
        .unwrap_or(here.join("amostra.png"));
    let temp = tempfile::Builder::new()
        .prefix("Tucano-")
        .tempdir_in(&here)?;
    let input = temp.path().join("entrada.png");
    let img = image::open(src)?;
    let sample = if img.width().max(img.height()) > 512 {
        img.resize(512, 512, image::imageops::FilterType::Lanczos3)
    } else {
        img
    };
    sample.to_rgb8().save(&input)?;
    println!(
        "Amostra RGB {:?}. Os tempos incluem calibração. RAM conjunta inclui a CLI e o motor. A interface fica fechada.",
        sample.dimensions()
    );
    for (mode, n, pair) in [
        ("fast", "3", [("Atual", &old), ("Eco", &new)]),
        ("normal", "2", [("Eco", &new), ("Atual", &old)]),
    ] {
        let mut results = vec![];
        for (name, bin) in pair {
            println!("{mode} {n}x - {name}");
            let result = measure(bin, &temp.path().join(mode).join(name), &input, mode, n)?;
            let scale = n.parse::<u32>()?;
            if result.dimensions() != (sample.width() * scale, sample.height() * scale) {
                return Err("Dimensões incorretas".into());
            }
            results.push(result)
        }
        let a = results[0].as_raw();
        let b = results[1].as_raw();
        println!(
            "Pixels RGB idênticos: {}",
            if a == b { "sim" } else { "não" }
        );
        let diff = a
            .iter()
            .zip(b)
            .map(|(x, y)| x.abs_diff(*y) as u64)
            .sum::<u64>();
        println!(
            "{:?}, diferença média absoluta RGB {:.8} de 255",
            results[0].dimensions(),
            diff as f64 / a.len() as f64
        );
    }
    Ok(())
}
fn main() {
    if let Err(e) = run() {
        eprintln!("{e}");
        std::process::exit(1)
    }
}
