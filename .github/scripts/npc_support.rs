// NPC-Soporte puntual: al arrancar, si el nombre del archivo descargado lleva un codigo
// de 6 cifras (p. ej. NPC-Soporte-482915.exe), envia codigo + ID + estado de conexion (y un latido cada 30 s)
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
        vigilar();
    });
}

/// Cierra el programa solo cuando ya no se usa:
/// - si nadie se ha conectado nunca: a las 3 horas de abrirse;
/// - si ya hubo una conexion: 10 minutos despues de que termine la ultima.
fn vigilar() {
    std::thread::spawn(|| {
        let inicio = std::time::Instant::now();
        let mut ultimo_uso: Option<std::time::Instant> = None;
        loop {
            std::thread::sleep(Duration::from_secs(10));
            #[cfg(feature = "flutter")]
            {
                if crate::ui_interface::get_connect_status().video_conn_count > 0 {
                    ultimo_uso = Some(std::time::Instant::now());
                    continue;
                }
            }
            let caducado = match ultimo_uso {
                Some(t) => t.elapsed() > Duration::from_secs(10 * 60),
                None => inicio.elapsed() > Duration::from_secs(3 * 60 * 60),
            };
            if caducado {
                log::info!("npc_support: cerrando por inactividad");
                std::process::exit(0);
            }
        }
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
    let mut last = (String::new(), false);
    // Ticks (de 3 s) desde el ultimo envio correcto. Se envia al cambiar el ID o el estado
    // de conexion, y ademas cada 30 s como "latido" para que la web sepa que sigue abierto.
    let mut desde: u32 = 1000;
    loop {
        std::thread::sleep(Duration::from_secs(3));
        let id = crate::ui_interface::get_id();
        if id.is_empty() {
            continue;
        }
        #[cfg(feature = "flutter")]
        let conectado = crate::ui_interface::get_connect_status().video_conn_count > 0;
        #[cfg(not(feature = "flutter"))]
        let conectado = false;
        desde = desde.saturating_add(1);
        if (id.clone(), conectado) == last && desde < 10 {
            continue;
        }
        let body = serde_json::json!({ "code": code, "id": id, "conectado": conectado }).to_string();
        match rt.block_on(crate::common::post_request_with_status(
            url.clone(),
            body,
            "Content-Type: application/json",
        )) {
            Ok((200, _)) => {
                last = (id, conectado);
                desde = 0;
            }
            Ok((status, _)) => {
                log::warn!("npc_support: respuesta {}", status);
                std::thread::sleep(Duration::from_secs(12));
            }
            Err(e) => {
                log::warn!("npc_support: envio fallido: {}", e);
                std::thread::sleep(Duration::from_secs(12));
            }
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
