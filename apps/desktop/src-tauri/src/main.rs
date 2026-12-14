#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod bridge;
use std::sync::Mutex;

type Control = Mutex<Option<bridge::Bridge>>;

#[tauri::command]
fn security(
    window: tauri::WebviewWindow,
    state: tauri::State<'_, Control>,
    operation: String,
) -> Result<String, &'static str> {
    let url = window.url().map_err(|_| "denied")?;
    if window.label() != "main"
        || url.port().is_some()
        || !matches!(
            (url.scheme(), url.host_str()),
            ("tauri", Some("localhost")) | ("http", Some("tauri.localhost"))
        )
    {
        return Err("denied");
    }
    let mut guard = state.lock().map_err(|_| "unavailable")?;
    let result = guard.as_mut().ok_or("unavailable")?.request(&operation);
    if result.is_err() || operation == "revoke" {
        *guard = None;
    }
    result
}

fn main() {
    let managed = std::env::args_os().nth(1).is_some_and(|a| a == "--managed");
    let child = if managed {
        bridge::Bridge::launch().ok()
    } else {
        None
    };
    let builder = tauri::Builder::default()
        .manage(Mutex::new(child))
        .invoke_handler(tauri::generate_handler![security]);
    #[cfg(feature = "smoke")]
    let builder = builder.plugin(
        tauri::plugin::Builder::<tauri::Wry>::new("smoke")
            .js_init_script(if managed {
                include_str!("managed.js")
            } else {
                include_str!("smoke.js")
            })
            .on_navigation(|webview, url| {
                use tauri::Manager;
                let code = match url.path() {
                    "/__smoke/online" => 41,
                    "/__smoke/offline" => 42,
                    "/__smoke/managed" => 43,
                    _ => return true,
                };
                webview.app_handle().exit(code);
                false
            })
            .build(),
    );
    builder
        .run(tauri::generate_context!())
        .expect("VibeFlow startup failed");
}
