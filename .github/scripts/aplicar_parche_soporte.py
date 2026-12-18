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
new = old + "    if let Some(v) = option_env!(\"NPC_SUPPORT_URL\") {\n        if !v.is_empty() {\n            config::OVERWRITE_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"approve-mode\".to_owned(), \"click\".to_owned());\n            config::HARD_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"conn-type\".to_owned(), \"incoming\".to_owned());\n            *config::APP_NAME.write().unwrap() = \"NPCSoporte\".to_owned();\n            for k in [\"npc-puntual\", \"disable-settings\", \"disable-installation\"] {\n                config::HARD_SETTINGS\n                    .write()\n                    .unwrap()\n                    .insert(k.to_owned(), \"Y\".to_owned());\n            }\n        }\n    }\n"
co.write_text(s.replace(old, new, 1), encoding="utf-8")


# 4) pantalla principal (Flutter): sin los tres puntos de ajustes ni la contrasena de un solo uso
hp = pathlib.Path("flutter/lib/desktop/pages/desktop_home_page.dart"); s = hp.read_text(encoding="utf-8")
cond = 'bind.mainGetHardOption(key: "npc-puntual") != "Y"'
old = "buildPopupMenu(context)\n"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, "if (" + cond + ") buildPopupMenu(context)\n", 1)
old = "if (!isOutgoingOnly) buildPasswordBoard(context),"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, "if (!isOutgoingOnly && " + cond + ") buildPasswordBoard(context),", 1)
old = 'child: Text(\n                    translate("Your Desktop"),\n                    style: Theme.of(context).textTheme.titleLarge,\n                  ),'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, 'child: bind.mainGetHardOption(key: "npc-puntual") == "Y" ? Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text("Soporte Remoto", style: Theme.of(context).textTheme.titleLarge), Text("npuntocero.es", style: TextStyle(fontSize: 13, color: Colors.grey))]) : Text(\n                    translate("Your Desktop"),\n                    style: Theme.of(context).textTheme.titleLarge,\n                  ),', 1)
old = '          if (!isOutgoingOnly)\n            Text(\n              translate("desk_tip"),'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, '          if (!isOutgoingOnly && ' + cond + ')\n            Text(\n              translate("desk_tip"),', 1)
hp.write_text(s, encoding="utf-8")

# 5) ventana de aceptacion (Flutter): solo "npuntoCerO Soporte quiere acceder a tu dispositivo", un solo boton Aceptar (acepta y eleva)
sp = pathlib.Path("flutter/lib/desktop/pages/server_page.dart"); s = sp.read_text(encoding="utf-8")
npc = 'bind.mainGetHardOption(key: "npc-puntual") == "Y"'
def rep(old, new):
    global s
    assert s.count(old) == 1, (s.count(old), old[:60])
    s = s.replace(old, new, 1)
rep("                  client.name,", "                  " + npc + ' ? "npuntoCerO Soporte" : client.name,')
rep('"(${client.peerId})",', npc + ' ? "" : "(${client.peerId})",')
rep(': "${translate("Request access to your device")}...",', ': ' + npc + ' ? "quiere acceder a tu dispositivo" : "${translate("Request access to your device")}...",')
rep(": _PrivilegeBoard(client: client),", ": (" + npc + " ? Offstage() : _PrivilegeBoard(client: client)),")
rep("text: 'Accept',\n                      textColor: Colors.white,", "text: " + npc + " ? 'Aceptar' : 'Accept',\n                      textColor: Colors.white,")
rep("onClick: () {\n                        handleAccept(context);\n                        windowManager.minimize();", "onClick: () {\n                        handleAccept(context);\n                        if (" + npc + " && canElevate && model.showElevation && client.type_() == ClientType.remote) handleElevate(context);\n                        windowManager.minimize();")
rep("            Expanded(\n              child: buildButton(\n                context,\n                color: Colors.transparent,", "            if (bind.mainGetHardOption(key: \"npc-puntual\") != \"Y\")\n            Expanded(\n              child: buildButton(\n                context,\n                color: Colors.transparent,")
rep("client.type_() == ClientType.remote &&\n        bind.mainGetBuildinOption(", 'bind.mainGetHardOption(key: "npc-puntual") != "Y" &&\n        client.type_() == ClientType.remote &&\n        bind.mainGetBuildinOption(')
sp.write_text(s, encoding="utf-8")

print("Parche soporte puntual aplicado.")
