use serde_json::json;
use std::{fs, path::Path, process::Command};
use tucano::{batch, prompts};
#[test]
fn isolated_workflows() {
    let d = tempfile::tempdir().unwrap();
    let root = d.path();
    std::env::set_var("LOCALAPPDATA", root);
    assert!(!prompts::enabled());
    assert_eq!(prompts::call("definir_prompts", &[json!(true)])["ok"], true);
    let data = json!("# Primeira\nTexto com acento ç\n# Outra\nRetrato");
    let preview = prompts::call("preview_prompts", &[data.clone(), json!(false)]);
    assert_eq!(preview["count"], 2, "{preview}");
    let args = [data, json!(false), json!(""), preview["revision"].clone()];
    assert_eq!(prompts::call("import_prompts", &args)["count"], 2);
    assert!(prompts::call("import_prompts", &args)["error"].is_string());
    let state = prompts::call("data", &[]);
    assert_eq!(state["queue"].as_array().unwrap().len(), 2);
    let id = state["queue"][0]["id"].clone();
    assert_eq!(
        prompts::call("save", &[id.clone(), json!("Teste"), json!("Corpo")])["ok"],
        true
    );
    assert_eq!(prompts::call("remove", &[id])["ok"], true);
    assert_eq!(
        prompts::call("definir_prompts", &[json!(false)])["ok"],
        true
    );
    assert!(!prompts::enabled());
    let files = (0..183)
        .map(|i| {
            let p = root.join(format!("á {i}.jpg"));
            fs::write(&p, b"invalid").unwrap();
            p
        })
        .collect();
    assert_eq!(batch::select(files)["rows"].as_array().unwrap().len(), 183);
    assert_eq!(batch::call("clear_batch", &[])["rows"], json!([]));
}
#[test]
#[ignore = "Testa a GPU real com executáveis compilados na pasta do projeto"]
fn native_formats() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let d = tempfile::Builder::new()
        .prefix("Tucano-")
        .tempdir_in(root)
        .unwrap();
    let base = d.path();
    let img = image::RgbaImage::from_fn(64, 48, |x, y| {
        image::Rgba([x as u8 * 3, y as u8 * 4, 122, if x < 25 { 0 } else { 255 }])
    });
    let cli = |name: &str| {
        Command::new(root.join("UpscaleCLI.exe"))
            .env("LOCALAPPDATA", base)
            .args(["upscale", "--scale", "2"])
            .arg(base.join(name))
            .output()
            .unwrap()
    };
    for name in ["alpha.png", "alpha.webp", "foto.jpg"] {
        let p = base.join(name);
        if name.ends_with("jpg") {
            image::DynamicImage::ImageRgba8(img.clone())
                .to_rgb8()
                .save(&p)
                .unwrap()
        } else {
            img.save(&p).unwrap()
        }
        let before = fs::read(&p).unwrap();
        let out = cli(name);
        assert!(
            out.status.success(),
            "{}",
            String::from_utf8_lossy(&out.stdout)
        );
        assert_eq!(fs::read(&p).unwrap(), before);
        let saved = image::open(base.join("upscaled").join(name)).unwrap();
        assert_eq!((saved.width(), saved.height()), (128, 96));
        if !name.ends_with("jpg") {
            let rgba = saved.into_rgba8();
            assert_eq!(rgba[(0, 0)][3], 0);
            assert_eq!(rgba[(127, 0)][3], 255);
        }
    }
    fs::copy(base.join("alpha.png"), base.join("real.jpg")).unwrap();
    assert!(String::from_utf8_lossy(&cli("real.jpg").stdout).contains("protected"));
    image::imageops::flip_horizontal(&img)
        .save_with_format(base.join("real.jpg"), image::ImageFormat::Png)
        .unwrap();
    let result = cli("real.jpg");
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stdout)
    );
    assert!(base.join("upscaled/real.png").exists());
    fs::write(base.join("erro.jpg"), b"not an image").unwrap();
    let invalid = cli("erro.jpg");
    assert!(!invalid.status.success());
    assert!(String::from_utf8_lossy(&invalid.stdout).contains("report"));
}
