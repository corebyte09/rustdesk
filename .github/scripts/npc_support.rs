// NPC-Soporte puntual: al arrancar, si el nombre del archivo descargado lleva un codigo
// de 6 cifras (p. ej. NPC-Soporte-482915.exe), envia codigo + ID + contrasena temporal
// a la direccion NPC_SUPPORT_URL (fijada al compilar). Si NPC_SUPPORT_URL esta vacia
// (variantes soporte/cliente), no hace nada.
use hbb_common::{log, tokio};
use std::{sync::Once, time::Duration};

static START: Once = Once::new();

pub fn code_from_name(name: &str) -> Option<String> {
    let mut run = String::new();
    for c in name.chars().chain(std::iter::once(' ')) {
        if c.is_ascii_digit() {
            run.push(c);
        } else {
            if run.len() == 6 {
                return Some(run);
            }
            run.clear();
        }
    }
    None
}

pub fn start() {
    let url = match option_env!("NPC_SUPPORT_URL") {
        Some(u) if !u.is_empty() => u.to_owned(),
        _ => return,
    };
    START.call_once(move || {
        let name = std::env::var(crate::common::PORTABLE_APPNAME_RUNTIME_ENV_KEY)
            .ok()
            .or_else(|| {
                std::env::current_exe()
                    .ok()
                    .and_then(|p| p.file_name().map(|n| n.to_string_lossy().to_string()))
            })
            .unwrap_or_default();
        let code = match code_from_name(&name) {
            Some(c) => c,
            None => {
                log::info!("npc_support: sin codigo en el nombre del archivo");
                return;
            }
        };
        std::thread::spawn(move || run(url, code));
    });
}

fn run(url: String, code: String) {
    let rt = match tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
    {
        Ok(rt) => rt,
        Err(e) => {
            log::error!("npc_support: runtime: {}", e);
            return;
        }
    };
    let mut last = (String::new(), String::new());
    // Hasta 1 hora, comprobando cada 3 s. Reenvia solo si cambian ID o contrasena.
    for _ in 0..1200 {
        std::thread::sleep(Duration::from_secs(3));
        let id = crate::ui_interface::get_id();
        let pw = crate::ui_interface::temporary_password();
        if id.is_empty() || (id.clone(), pw.clone()) == last {
            continue;
        }
        let body = serde_json::json!({ "code": code, "id": id, "password": pw }).to_string();
        match rt.block_on(crate::common::post_request_with_status(
            url.clone(),
            body,
            "Content-Type: application/json",
        )) {
            Ok((200, _)) => last = (id, pw),
            Ok((status, _)) => log::warn!("npc_support: respuesta {}", status),
            Err(e) => log::warn!("npc_support: envio fallido: {}", e),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn parses() {
        assert_eq!(code_from_name("NPC-Soporte-482915.exe"), Some("482915".into()));
        assert_eq!(code_from_name("NPC-Soporte-482915 (1).exe"), Some("482915".into()));
        assert_eq!(code_from_name("NPC-Soporte.exe"), None);
        assert_eq!(code_from_name("NPC-12345.exe"), None);
        assert_eq!(code_from_name("NPC-1234567.exe"), None);
    }
}
