import pathlib

# 1) modulo nuevo
lib = pathlib.Path("src/lib.rs"); s = lib.read_text(encoding="utf-8")
old = "/// cbindgen:ignore\npub mod common;\n"
assert s.count(old) == 1, s.count(old)
lib.write_text(s.replace(old, old + "pub mod npc_support;\n", 1), encoding="utf-8")

# 2) arrancar el envio al final de core_main (solo el proceso con interfaz llega aqui)
cm = pathlib.Path("src/core_main.rs"); s = cm.read_text(encoding="utf-8")
old = "    //_async_logger_holder.map(|x| x.flush());\n    #[cfg(feature = \"flutter\")]\n    return Some(flutter_args);"
assert s.count(old) == 1, s.count(old)
new = "    crate::npc_support::start();\n" + old
cm.write_text(s.replace(old, new, 1), encoding="utf-8")

# 3) exigir contrasena + clic de Aceptar en la variante puntual (en todos los procesos)
co = pathlib.Path("src/common.rs"); s = co.read_text(encoding="utf-8")
old = "                .insert(\"hide-outgoing-ui\".to_owned(), v.to_owned());\n        }\n    }\n"
assert s.count(old) == 1, s.count(old)
new = old + "    if let Some(v) = option_env!(\"NPC_SUPPORT_URL\") {\n        if !v.is_empty() {\n            config::OVERWRITE_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"approve-mode\".to_owned(), \"password-click\".to_owned());\n        }\n    }\n"
co.write_text(s.replace(old, new, 1), encoding="utf-8")
print("Parche soporte puntual aplicado.")
