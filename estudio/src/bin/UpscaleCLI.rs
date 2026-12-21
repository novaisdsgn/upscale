use serde_json::{json, Value as V};
use std::{io::Read, path::PathBuf};
use tucano::{batch, engine, home, prompts};
fn upscale(a: &[String]) -> Result<V, String> {
    let mut args = a.iter();
    let mut scale = 3u32;
    let mut fast = true;
    let mut dry = false;
    let mut src = None;
    let mut paths: Vec<PathBuf> = vec![];
    while let Some(arg) = args.next() {
        match arg.as_str() {
            "--scale" => {
                scale = match args.next().map(String::as_str) {
                    Some("2") => 2,
                    Some("3") => 3,
                    _ => return Err("Escolha 2 ou 3.".into()),
                }
            }
            "--mode" => {
                fast = match args.next().map(String::as_str) {
                    Some("fast") => true,
                    Some("normal") => false,
                    _ => return Err("Escolha fast ou normal.".into()),
                }
            }
            "--dry-run" => dry = true,
            "--file" => src = Some(args.next().ok_or("Informe a lista.")?),
            x if x.starts_with('-') => return Err("Opção inválida.".into()),
            _ => paths.push(PathBuf::from(arg)),
        }
    }
    if let Some(s) = src {
        if !paths.is_empty() {
            return Err("Use uma lista ou caminhos.".into());
        }
        let input: Box<dyn Read> = if s == "-" {
            Box::new(std::io::stdin())
        } else {
            Box::new(std::fs::File::open(s).map_err(|_| "Lista indisponível")?)
        };
        paths = serde_json::from_reader(input.take(4194304)).map_err(|_| "Lista JSON inválida.")?
    }
    if paths.is_empty() || paths.len() > 1000 {
        return Err("Selecione de 1 a 1000 imagens.".into());
    }
    let folder = std::path::absolute(&paths[0])
        .map_err(|_| "Caminho inválido")?
        .parent()
        .ok_or("Sem pasta")?
        .join("upscaled");
    let state = batch::select(paths);
    if let Some(e) = state["error"].as_str() {
        return Err(e.to_owned());
    }
    if dry {
        return Ok(
            json!({"ok":true,"dry_run":true,"count":state["rows"].as_array().unwrap().len(),"folder":folder}),
        );
    }
    let mut state = batch::call("start_batch", &[json!(scale), json!(fast), json!(false)]);
    while state["busy"] == true {
        std::thread::sleep(std::time::Duration::from_millis(100));
        state = batch::call("batch_status", &[])
    }
    state["ok"] = json!(
        state["error"].is_null()
            && state["rows"]
                .as_array()
                .is_some_and(|r| !r.is_empty() && r.iter().all(|i| i["status"] == "done"))
    );
    Ok(state)
}
fn command(a: &[String]) -> Result<V, String> {
    match a.first().map(String::as_str) {
        Some("prompts") => Ok(prompts::cli(&a[1..])),
        Some("upscale") => upscale(&a[1..]),
        Some("migrate-install") if home().join("principal.flag").is_file() => {
            tucano::migration::run(a.get(1).map(String::as_str) == Some("1")).map_err(|_| {
                "Falha na conversão. Os dados antigos foram preservados.".to_owned()
            })?;
            Ok(json!({"ok":true}))
        }
        Some("prepare-engine") => {
            engine::prepare()?;
            Ok(json!({"ok":true,"engine_present":true}))
        }
        Some("status") => {
            let d = home().join("motor");
            let models: Vec<_> = [
                "realesr-animevideov3-x2",
                "realesr-animevideov3-x3",
                "realesrgan-x4plus",
            ]
            .into_iter()
            .filter(|n| {
                ["bin", "param"]
                    .iter()
                    .all(|e| d.join(format!("models/{n}.{e}")).is_file())
            })
            .collect();
            Ok(
                json!({"ok":true,"version":1,"app_version":env!("CARGO_PKG_VERSION"),"prompts_enabled":prompts::enabled(),"engine_present":d.join("realesrgan-ncnn-vulkan.exe").is_file(),"models":models}),
            )
        }
        None | Some("schema" | "--help") => Ok(
            json!({"ok":true,"version":1,"encoding":"UTF-8","max_bytes":4194304,"commands":["status","prepare-engine","prompts list [--full]","prompts add --file PATH|- [--format text|json] [--new-round NAME] [--request-id KEY] [--dry-run]","upscale [--scale 2|3] [--mode fast|normal] [--dry-run] (PATH... | --file PATH|-)"],"prompts":{"default":"append","enabled_by":"GUI","max_items":500,"json":[{"title":"Título opcional","body":"Texto"}],"text":"# Título\nTexto\n# Outro\nTexto 2","limits":{"title":500,"body":200000},"request_id":"[a-zA-Z0-9._:-]{1,128}"},"upscale":{"json":["C:\\Fotos\\A.png"],"copies_only":true,"same_folder":true,"scale":3,"mode":"fast"}}),
        ),
        _ => Err("Comando desconhecido. Consulte schema.".into()),
    }
}
fn main() {
    let v = command(&std::env::args().skip(1).collect::<Vec<_>>())
        .unwrap_or_else(|e| json!({"ok":false,"error":e}));
    println!("{v}");
    if v["ok"] != true {
        std::process::exit(1)
    }
}
