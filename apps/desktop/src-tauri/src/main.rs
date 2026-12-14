#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    let builder = tauri::Builder::default();
    #[cfg(feature = "smoke")]
    let builder = builder.plugin(
        tauri::plugin::Builder::<tauri::Wry>::new("smoke")
            .js_init_script(include_str!("smoke.js"))
            .on_navigation(|webview, url| {
                use tauri::Manager;
                let code = match url.path() {
                    "/__smoke/online" => 41,
                    "/__smoke/offline" => 42,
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
