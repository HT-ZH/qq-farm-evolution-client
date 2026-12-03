#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::{
    net::TcpListener,
    process::{Child, Command, Stdio},
    sync::Mutex,
    thread,
    time::Duration,
};

use tauri::{Manager, RunEvent};

struct BackendProcess(Mutex<Option<Child>>);

fn find_free_port() -> std::io::Result<u16> {
    let listener = TcpListener::bind(("127.0.0.1", 0))?;
    Ok(listener.local_addr()?.port())
}

fn main() {
    let app = tauri::Builder::default()
        .setup(|app| -> Result<(), Box<dyn std::error::Error>> {
            let handle = app.handle().clone();
            let port = find_free_port()?;

            let mut resource_dir = app.path().resource_dir()?;
            if !resource_dir.join("node").exists() {
                resource_dir = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"));
            }

            let node_name = if cfg!(windows) { "node.exe" } else { "node" };
            let node_path = resource_dir.join("node").join(node_name);
            let core_dir = resource_dir.join("evolution").join("core");
            let data_dir = app.path().app_data_dir()?.join("data");
            std::fs::create_dir_all(&data_dir)?;

            let mut cmd = Command::new(&node_path);
            cmd.current_dir(&core_dir)
                .arg("client.js")
                .env("ADMIN_PORT", port.to_string())
                .env("FARM_DATA_DIR", &data_dir)
                .env("NODE_ENV", "production")
                .env("CAPTURE_ADVERTISE_IPS", "127.0.0.1")
                .stdout(Stdio::null())
                .stderr(Stdio::null());

            #[cfg(windows)]
            {
                use std::os::windows::process::CommandExt;
                const CREATE_NO_WINDOW: u32 = 0x0800_0000;
                cmd.creation_flags(CREATE_NO_WINDOW);
            }

            let child = cmd.spawn().map_err(|e| {
                std::io::Error::new(
                    e.kind(),
                    format!("无法启动 Node 后端 {}：{}", node_path.display(), e),
                )
            })?;
            app.manage(BackendProcess(Mutex::new(Some(child))));

            thread::spawn(move || {
                for _ in 0..120 {
                    if TcpListener::bind(("127.0.0.1", port)).is_err() {
                        if let Some(window) = handle.get_webview_window("main") {
                            let _ = window.eval(&format!(
                                "window.location.replace('http://127.0.0.1:{port}')"
                            ));
                        }
                        return;
                    }
                    thread::sleep(Duration::from_millis(500));
                }
                if let Some(window) = handle.get_webview_window("main") {
                    let _ = window.eval(
                        "document.body.innerHTML='<div class=\"err\">后端启动超时，请检查 resources/runtime 是否完整</div>'",
                    );
                }
            });

            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("Tauri 初始化失败");

    app.run(|app: &tauri::AppHandle, event| {
        if matches!(event, RunEvent::Exit) {
            if let Some(state) = app.try_state::<BackendProcess>() {
                if let Ok(mut guard) = state.0.lock() {
                    if let Some(child) = guard.as_mut() {
                        let _ = child.kill();
                        let _ = child.wait();
                    }
                }
            }
        }
    });
}
