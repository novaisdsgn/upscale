#![windows_subsystem = "windows"]
use serde_json::{json, Value as V};
use std::{fs, path::PathBuf, thread, time::Duration};
use tao::{
    dpi::LogicalSize,
    event::{Event, WindowEvent},
    event_loop::{ControlFlow, EventLoopBuilder},
    platform::windows::WindowExtWindows,
    window::WindowBuilder,
};
use tucano::{batch, home, profile, prompts, system::*};
use wry::{DragDropEvent, NewWindowResponse, WebContext, WebViewBuilder};
mod menu;
mod usage;
enum Msg {
    Request(String),
    Reply(u64, V),
    Drag(bool),
    Drop(Vec<PathBuf>),
    Quit,
}
fn html(light: bool) -> String {
    let mut bytes = [0; 16];
    getrandom::fill(&mut bytes).unwrap();
    let n = format!("{:032x}", u128::from_ne_bytes(bytes));
    let css = include_str!("../ui/fila.css");
    let mut h=include_str!("../ui/interface.html").replace("{{VERSION}}",env!("CARGO_PKG_VERSION"))
 .replace("<link rel=\"stylesheet\" href=\"fila.css\">",&format!(r#"<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-{n}'; style-src 'nonce-{n}'; base-uri 'none'; form-action 'none'"><style nonce="{n}">{css}</style>"#));
    if light {
        h = h.replace(
            "<html lang=\"pt-BR\">",
            "<html lang=\"pt-BR\" data-theme=\"light\">",
        )
    }
    for (name, s) in [
        ("bridge", include_str!("../ui/bridge.js")),
        ("fila", include_str!("../ui/fila.js")),
        ("upscale", include_str!("../ui/upscale.js")),
    ] {
        h = h
            .replace(&format!("<script defer src=\"{name}.js\"></script>"), "")
            .replace(
                "</body>",
                &format!("<script nonce=\"{n}\">{s}</script></body>"),
            )
    }
    h
}
fn run(m: &str, a: &[V]) -> V {
    match m {
        "batch_status" | "clear_batch" | "start_batch" | "stop_batch" | "open_output" => {
            batch::call(m, a)
        }
        "nova_versao" => json!(update()),
        "memory_usage" => usage::current(),
        "abrir_versao" => json!(open(
            "https://github.com/novaisdsgn/upscale/releases/latest"
        )),
        "open_licenses" => {
            let dir = home().join("licenses");
            if dir.is_dir() && !dir.is_symlink() && open(dir) {
                json!({"ok":true})
            } else {
                json!({"error":"Confira a pasta licenses do Tucano."})
            }
        }
        "definir_tema" => json!(a.first().and_then(V::as_bool).is_some_and(|b| fs::write(
            profile().join("tema"),
            if b { "light" } else { "dark" }
        )
        .is_ok())),
        _ => prompts::call(m, a),
    }
}
fn window_control(window: &tao::window::Window, cmd: &str) -> V {
    use tao::window::ResizeDirection::*;
    match cmd {
        "min" => window.set_minimized(true),
        "max" => {
            let next = !window.is_maximized();
            window.set_maximized(next);
            return json!(next);
        }
        "close" => unsafe {
            use windows_sys::Win32::UI::WindowsAndMessaging::{PostMessageW, WM_CLOSE};
            PostMessageW(window.hwnd() as _, WM_CLOSE, 0, 0);
        },
        "drag" => {
            let _ = window.drag_window();
        }
        edge if !window.is_maximized() => {
            let dir = match edge {
                "n" => North,
                "s" => South,
                "e" => East,
                "w" => West,
                "ne" => NorthEast,
                "se" => SouthEast,
                "nw" => NorthWest,
                "sw" => SouthWest,
                _ => return V::Null,
            };
            let _ = window.drag_resize_window(dir);
        }
        _ => {}
    }
    V::Null
}
fn main() {
    // The installer waits for an exit code without redirecting console output.
    if std::env::args_os().nth(1).as_deref() == Some(std::ffi::OsStr::new("--prepare-profile")) {
        if !home().join("principal.flag").is_file() {
            std::process::exit(20)
        }
        let light = std::env::args_os().nth(2).as_deref() == Some(std::ffi::OsStr::new("1"));
        let code = match tucano::migration::run(light) {
            Ok(()) => 0,
            Err(e) if e.downcast_ref::<std::io::Error>().is_some() => 21,
            Err(e) if e.downcast_ref::<rusqlite::Error>().is_some() => 22,
            Err(_) => 23,
        };
        std::process::exit(code)
    }
    if let Err(e) = start() {
        alert(&e);
        std::process::exit(1)
    }
}
fn start() -> Result<(), String> {
    let mut paths: Vec<PathBuf> = std::env::args_os().skip(1).map(Into::into).collect();
    match paths.first().and_then(|p| p.to_str()).unwrap_or("") {
        "--ampliar" if paths.len() == 2 => return batch::flash(paths.remove(1)),
        "--pasta" if paths.len() == 2 => {
            paths = tucano::images(&paths[1]);
            if paths.is_empty() {
                return Err("Nenhuma imagem nesta pasta.".into());
            }
        }
        "--menu" if paths.len() == 2 => {
            paths = menu::collect(&paths[1])?;
            if paths.is_empty() {
                return Ok(());
            }
        }
        "--upscale" => {
            paths = serde_json::from_reader(std::io::stdin()).map_err(|_| "Seleção inválida")?
        }
        _ => {}
    }
    if !paths.is_empty() {
        let state = batch::select(paths);
        if let Some(e) = state["error"].as_str() {
            return Err(e.into());
        }
    }
    let light = fs::read_to_string(profile().join("tema")).is_ok_and(|s| s == "light");
    let ev = EventLoopBuilder::<Msg>::with_user_event().build();
    use tao::platform::windows::{IconExtWindows, WindowBuilderExtWindows};
    let window = WindowBuilder::new()
        .with_window_icon(tao::window::Icon::from_resource(1, None).ok())
        .with_title(concat!(
            "Tucano · Ampliador de imagens v",
            env!("CARGO_PKG_VERSION")
        ))
        .with_inner_size(LogicalSize::new(480, 672))
        .with_min_inner_size(LogicalSize::new(360, 450))
        .with_decorations(false)
        .with_undecorated_shadow(true)
        .with_always_on_top(false)
        .build(&ev)
        .map_err(|e| e.to_string())?;
    let proxy = ev.create_proxy();
    let ipc = proxy.clone();
    let drag = proxy.clone();
    let mut context = WebContext::new(Some(profile().join("WebView")));
    use wry::WebViewBuilderExtWindows;
    let view = WebViewBuilder::new_with_web_context(&mut context)
        .with_additional_browser_args(
            "--disable-gpu --disable-gpu-compositing --disable-features=msWebOOUI,msPdfOOUI",
        )
        .with_incognito(true)
        .with_background_color(if light {
            (246, 250, 248, 255)
        } else {
            (16, 28, 28, 255)
        })
        .with_html(html(light))
        .with_navigation_handler({
            let first = std::cell::Cell::new(true);
            move |u| {
                first.replace(false)
                    && (u.starts_with("data:text/html") || u == "about:blank" || u.is_empty())
            }
        })
        .with_new_window_req_handler(|_, _| NewWindowResponse::Deny)
        .with_ipc_handler(move |req| {
            if req.body().len() <= 26000000 {
                let _ = ipc.send_event(Msg::Request(req.body().clone()));
            }
        })
        .with_drag_drop_handler(move |d| {
            let _ = match d {
                DragDropEvent::Enter { .. } => drag.send_event(Msg::Drag(true)),
                DragDropEvent::Leave => drag.send_event(Msg::Drag(false)),
                DragDropEvent::Drop { paths, .. } => drag.send_event(Msg::Drop(paths)),
                _ => return true,
            };
            true
        })
        .build(&window)
        .map_err(|e| format!("WebView2: {e}"))?;
    let mut dropped = Vec::new();
    let mut closing = false;
    ev.run(move |event,_,flow|{
 *flow=ControlFlow::Wait;
 match event{
 Event::WindowEvent{event:WindowEvent::CloseRequested,..} if !closing=>{
 closing=true;window.set_visible(false);let p=proxy.clone();
 thread::spawn(move||{batch::call("stop_batch",&[]);while batch::busy(){thread::sleep(Duration::from_millis(150));}let _=p.send_event(Msg::Quit);});},
 Event::WindowEvent{event:WindowEvent::Resized(_),..}=>{let _=view.evaluate_script(&format!("window.reflectMaximized?.({})",window.is_maximized()));}, Event::UserEvent(Msg::Quit)=>*flow=ControlFlow::Exit,
 Event::UserEvent(Msg::Drag(b))=>{let _=view.evaluate_script(if b{"dropHint.hidden=!canDrop()"}else{"dropHint.hidden=true"});},
 Event::UserEvent(Msg::Drop(paths))=>{dropped=paths;let _=view.evaluate_script("dropHint.hidden=true;if(canDrop()){if(tab!=='utab')selectTab('utab');selectImages('native')}");},
 Event::UserEvent(Msg::Reply(id,v))=>{let _=view.evaluate_script(&format!("window.tucanoReply({id},{v})"));},
 Event::UserEvent(Msg::Request(msg)) if !closing=>{
 let Ok(v)=serde_json::from_str::<V>(&msg) else{return};
 let (Some(id),Some(m),Some(args))=(v["id"].as_u64(),v["method"].as_str(),v["args"].as_array()) else{return};
 let tx=proxy.clone();
 let result=match m{
 "window_control"=>window_control(&window,args.first().and_then(V::as_str).unwrap_or("")), "pin"=>{window.set_always_on_top(args.first().and_then(V::as_bool).unwrap_or(false));json!(true)},
 "pick_images"=>pick(window.hwnd() as _).map(batch::select).unwrap_or_else(|e|json!({"error":e})),
 "accept_drop"=>batch::select(std::mem::take(&mut dropped)),
 "connect"|"send"|"nova_versao"|"memory_usage"=>{let m=m.to_owned();let args=args.clone();thread::spawn(move||{let result=run(&m,&args);let _=tx.send_event(Msg::Reply(id,result));});return},
 _=>run(m,args)};
 let _=tx.send_event(Msg::Reply(id,result));
 },_=>{}
 }
 })
}
