//! Read-only client of the installed shared manager. No bootstrap duplication.
use serde::Deserialize;
use std::{collections::BTreeMap, error::Error, io::{self, Read}, process::{Command, Stdio}};
pub const MAX_SNAPSHOT_BYTES: usize = 4 * 1024 * 1024;
pub type Result<T> = std::result::Result<T, Box<dyn Error + Send + Sync>>;
#[derive(Debug, Deserialize)]
pub struct FontResource {
    pub requested: String,
    pub effective: String,
    pub available: bool,
    pub resolved_path: Option<String>,
    pub native_effective: String,
    pub native_custom_font_supported: bool,
}
#[derive(Debug, Deserialize)]
pub struct Snapshot {
    pub schema_version: u32,
    pub palette: String,
    pub icon_pack: String,
    pub font: String,
    pub colors: BTreeMap<String, String>,
    pub font_resource: FontResource,
    pub filetypes: BTreeMap<String, Vec<String>>,
    pub requested: BTreeMap<String, String>,
    pub provenance: BTreeMap<String, String>,
    pub diagnostics: Vec<String>,
}
pub fn decode(bytes: &[u8]) -> Result<Snapshot> {
    if bytes.len() > MAX_SNAPSHOT_BYTES { return Err("snapshot too large".into()); }
    let s: Snapshot = serde_json::from_slice(bytes)?;
    if s.schema_version != 1 || s.palette.is_empty() || s.icon_pack.is_empty() {
        return Err("unsupported or incomplete snapshot".into());
    }
    Ok(s)
}
/// Blocking startup operation. Call on a worker if using a GUI event loop.
pub fn resolve(app_id: &str) -> Result<Snapshot> {
    fn spawn(path: &std::ffi::OsStr, app: &str) -> io::Result<std::process::Child> {
        let mut c = Command::new(path);
        c.args(["config","resolve","--json"]);
        if !app.is_empty() { c.args(["--app",app]); }
        c.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::null()).spawn()
    }
    let mut child = match spawn("termux-gui-config".as_ref(),app_id) {
        Ok(c) => c,
        Err(e) if e.kind()==io::ErrorKind::NotFound => {
            let home = std::env::var_os("HOME").ok_or("HOME unavailable")?;
            spawn(std::path::PathBuf::from(home).join(".local/bin/termux-gui-config").as_os_str(),app_id)?
        },
        Err(e) => return Err(e.into()),
    };
    let mut data = Vec::new();
    let read = child.stdout.take().ok_or("no stdout")?.take((MAX_SNAPSHOT_BYTES+1) as u64).read_to_end(&mut data);
    if read.is_err() || data.len()>MAX_SNAPSHOT_BYTES {
        let _=child.kill(); let _=child.wait();
        read?;
        return Err("snapshot too large".into());
    }
    if !child.wait()?.success() { return Err("configuration manager failed".into()); }
    decode(&data)
}
impl Snapshot {
    pub fn matches_type(&self, filename: &str, category: &str) -> bool {
        let name=filename.to_lowercase();
        let category=category.to_lowercase();
        match category.as_str() {
            "media"=>["image","video","audio"].iter().any(|k| self.matches_type(&name,k)),
            "unknown"=>!self.filetypes.keys().any(|k| k!="media" && k!="unknown" && self.matches_type(&name,k)),
            k=>self.filetypes.get(k).is_some_and(|exts| exts.iter().any(|e| name.ends_with(&format!(".{}",e.trim_start_matches('.').to_lowercase())))),
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn unsupported() { assert!(decode(br#"{"schema_version":2}"#).is_err()); }
    #[test]
    fn installed() {
        if std::env::var("TGC_INTEGRATION").as_deref()!=Ok("1") { return; }
        let s=resolve("rust-consumer").unwrap();
        assert!(s.matches_type("A.MP4","media"));
        assert!(s.matches_type("README","unknown"));
        assert!(s.colors.contains_key("background"));
    }
}
