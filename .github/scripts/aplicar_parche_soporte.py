import os
import sys
import pathlib

# 0) PARA TODAS LAS VARIANTES (incluida soporte): el enlace npcpuestoremoto://connection/new/ID?alias=NOMBRE
#    guarda NOMBRE como nombre del equipo, y asi sale en la pestana de la conexion.
cp = pathlib.Path("flutter/lib/common.dart"); c = cp.read_text(encoding="utf-8")
old = '  var key = queryParameters["key"];\n  if (id != null) {\n    if (key != null) {'
assert c.count(old) == 1, c.count(old)
c = c.replace(old, '  final npcAlias = queryParameters["alias"];\n  if (id != null && npcAlias != null && npcAlias.isNotEmpty) {\n    bind.mainSetPeerAlias(id: id.split("?").first, alias: npcAlias);\n  }\n' + old, 1)
cp.write_text(c, encoding="utf-8")

# Si no es la variante puntual (NPC_SUPPORT_URL vacia), no se hace nada mas.
if not os.environ.get("NPC_SUPPORT_URL"):
    print("Parche de nombre de cliente aplicado (variante sin soporte puntual).")
    sys.exit(0)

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
new = old + "    if let Some(v) = option_env!(\"NPC_SUPPORT_URL\") {\n        if !v.is_empty() {\n            config::OVERWRITE_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"approve-mode\".to_owned(), \"click\".to_owned());\n            config::HARD_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"conn-type\".to_owned(), \"incoming\".to_owned());\n            *config::APP_NAME.write().unwrap() = \"NPCSoporte\".to_owned();\n            if let Ok(Some(ma)) = mac_address::get_mac_address() {\n                let mut nid = 0u32;\n                for x in &ma.bytes()[2..] {\n                    nid = (nid << 8) | (*x as u32);\n                }\n                nid = (nid ^ 0x0AB5C3D1) & 0x1FFFFFFF;\n                config::Config::set_id(&nid.to_string());\n            }\n            for k in [\"npc-puntual\", \"disable-settings\", \"disable-installation\"] {\n                config::HARD_SETTINGS\n                    .write()\n                    .unwrap()\n                    .insert(k.to_owned(), \"Y\".to_owned());\n            }\n        }\n    }\n"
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
old = "  void initState() {\n    super.initState();\n    _updateTimer = periodic_immediate(const Duration(seconds: 1), () async {\n      await gFFI.serverModel.fetchID();"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, "  void initState() {\n    super.initState();\n    if (bind.mainGetHardOption(key: \"npc-puntual\") == \"Y\") {\n      Future.delayed(const Duration(seconds: 3), () => windowManager.minimize());\n    }\n    _updateTimer = periodic_immediate(const Duration(seconds: 1), () async {\n      await gFFI.serverModel.fetchID();", 1)
old = '                        Text(\n                          translate("ID"),'
assert s.count(old) == 1, s.count(old)
s = s.replace(old, '                        Text(\n                          bind.mainGetHardOption(key: "npc-puntual") == "Y" ? "" : translate("ID"),', 1)
old = "                      child: TextFormField(\n                        controller: model.serverId,"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, '                      child: bind.mainGetHardOption(key: "npc-puntual") == "Y" ? Padding(padding: EdgeInsets.only(top: 8), child: AnimatedBuilder(animation: model, builder: (context, _) => Text(model.npcConectado ? "Su técnico está conectado" : "Esperando a su técnico…", style: TextStyle(fontSize: 18)))) : TextFormField(\n                        controller: model.serverId,', 1)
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
rep("          _buildClientAvatar().marginOnly(right: 10.0),", "          (" + npc + " ? Container(width: 70, height: 70, padding: EdgeInsets.all(8), decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(15.0)), child: loadIcon(54)) : _buildClientAvatar()).marginOnly(right: 10.0),")
sp.write_text(s, encoding="utf-8")
mp = pathlib.Path("flutter/lib/models/server_model.dart"); m = mp.read_text(encoding="utf-8")
old = "        label: client.name,\n        closable: false,"
assert m.count(old) == 1, m.count(old)
m = m.replace(old, '        label: ' + npc + ' ? "Soporte Remoto" : client.name,\n        closable: false,', 1)
old = "  int _connectStatus = 0; // Rendezvous Server status\n"
assert m.count(old) == 1, m.count(old)
m = m.replace(old, old + "  bool npcConectado = false;\n", 1)
old = "      if (statusNum != _connectStatus) {\n        _connectStatus = statusNum;\n        notifyListeners();\n      }\n"
assert m.count(old) == 1, m.count(old)
m = m.replace(old, old + "      final npcConn = ((connectionStatus['video_conn_count'] ?? 0) as int) > 0;\n      if (npcConn != npcConectado) {\n        npcConectado = npcConn;\n        notifyListeners();\n      }\n", 1)
mp.write_text(m, encoding="utf-8")

print("Parche soporte puntual aplicado.")
