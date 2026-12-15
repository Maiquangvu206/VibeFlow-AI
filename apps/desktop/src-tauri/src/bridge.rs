//! Only the native parent holds the anonymous pipe and session token.
use std::io::{BufRead, BufReader, Write};
use std::process::{Child, Command, Stdio};
use std::sync::mpsc::{sync_channel, Receiver};
use std::time::Duration;

pub struct Bridge {
    child: Child,
    replies: Receiver<String>,
    token: String,
}

impl Drop for Bridge {
    fn drop(&mut self) {
        drop(self.child.stdin.take());
        for _ in 0..40 {
            if matches!(self.child.try_wait(), Ok(Some(_))) {
                return;
            }
            std::thread::sleep(Duration::from_millis(100));
        }
        let _ = self.child.kill();
        let _ = self.child.wait();
    }
}

fn trusted_entry(path: &std::path::Path, directory: bool) -> bool {
    let Ok(meta) = path.symlink_metadata() else {
        return false;
    };
    if meta.is_symlink() || (directory && !meta.is_dir()) || (!directory && !meta.is_file()) {
        return false;
    }
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        if meta.file_attributes() & 0x400 != 0 {
            return false;
        }
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        if meta.mode() & 0o002 != 0 || (!directory && meta.nlink() != 1) {
            return false;
        }
    }
    true
}

impl Bridge {
    pub fn launch() -> Result<Self, &'static str> {
        let exe = std::env::current_exe().map_err(|_| "unavailable")?;
        let base = exe.parent().ok_or("unavailable")?.join("vibeflow-api");
        let path = base.join(if cfg!(windows) {
            "vibeflow-api.exe"
        } else {
            "vibeflow-api"
        });
        if !trusted_entry(&base, true) || !trusted_entry(&path, false) {
            return Err("unavailable");
        }
        let mut command = Command::new(path);
        command.env_clear();
        for key in [
            "HOME",
            "USERPROFILE",
            "LOCALAPPDATA",
            "APPDATA",
            "SYSTEMROOT",
            "WINDIR",
            "TEMP",
            "TMP",
            "TMPDIR",
            "LANG",
            "XDG_DATA_HOME",
            "XDG_RUNTIME_DIR",
            "DBUS_SESSION_BUS_ADDRESS",
        ] {
            if let Some(value) = std::env::var_os(key) {
                command.env(key, value);
            }
        }
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            command.creation_flags(0x08000000);
        }
        let mut child = command
            .arg("--managed")
            .current_dir(base)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .map_err(|_| "unavailable")?;
        let stdout = child.stdout.take().ok_or("unavailable")?;
        let (tx, replies) = sync_channel(1);
        std::thread::spawn(move || {
            for line in BufReader::new(stdout).lines().map_while(Result::ok) {
                if tx.send(line).is_err() {
                    break;
                }
            }
        });
        let mut bridge = Self {
            child,
            replies,
            token: String::new(),
        };
        let token = bridge.receive()?;
        if token.len() != 43
            || !token
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_')
        {
            return Err("unavailable");
        }
        bridge.token = token;
        Ok(bridge)
    }

    fn receive(&self) -> Result<String, &'static str> {
        self.replies
            .recv_timeout(Duration::from_secs(15))
            .map_err(|_| "unavailable")
    }

    pub fn request(&mut self, operation: &str) -> Result<String, &'static str> {
        if !allowed(operation) {
            return Err("denied");
        }
        let input = self.child.stdin.as_mut().ok_or("unavailable")?;
        writeln!(input, "{} {}", self.token, operation).map_err(|_| "unavailable")?;
        self.receive()
    }
}

fn allowed(operation: &str) -> bool {
    if let Some(data) = operation.strip_prefix("portal ") {
        return data.len() <= 1_500_000 && !data.contains(['\r', '\n']);
    }
    matches!(
        operation,
        "status"
            | "initialize"
            | "backup"
            | "checkpoint"
            | "restore"
            | "stop"
            | "pause"
            | "resume"
            | "revoke"
    )
}

#[test]
fn restrict_control_protocol() {
    assert!(allowed("status"));
    assert!(!allowed("status\nstop"));
    assert!(!allowed("execute"));
    assert!(allowed("portal {}"));
    assert!(!allowed("portal {}\nstop"));
}

#[test]
fn rejects_wrong_entry_type() {
    let exe = std::env::current_exe().unwrap();
    assert!(!trusted_entry(&exe, true));
    assert!(!trusted_entry(exe.parent().unwrap(), false));
}
