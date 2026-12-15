import pathlib


def reemplazar_una_vez(texto, viejo, nuevo, nombre):
    """Sustituye 'viejo' por 'nuevo' y hace fallar la build si no encaja exactamente una vez."""
    n = texto.count(viejo)
    assert n == 1, "%s: el patron aparece %d veces (debe ser 1)" % (nombre, n)
    return texto.replace(viejo, nuevo, 1)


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

# 3) variante puntual (en todos los procesos): exigir que el cliente pulse Aceptar
#    y marcar la variante para que la interfaz (Dart) lo sepa
co = pathlib.Path("src/common.rs"); s = co.read_text(encoding="utf-8")
old = "                .insert(\"hide-outgoing-ui\".to_owned(), v.to_owned());\n        }\n    }\n"
assert s.count(old) == 1, s.count(old)
new = old + "    if let Some(v) = option_env!(\"NPC_SUPPORT_URL\") {\n        if !v.is_empty() {\n            config::OVERWRITE_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"approve-mode\".to_owned(), \"click\".to_owned());\n            config::HARD_SETTINGS\n                .write()\n                .unwrap()\n                .insert(\"npc-puntual\".to_owned(), \"Y\".to_owned());\n        }\n    }\n"
co.write_text(s.replace(old, new, 1), encoding="utf-8")

# 4) ventana de aviso de conexion entrante (Dart): solo en la variante puntual
sp = pathlib.Path("flutter/lib/desktop/pages/server_page.dart"); s = sp.read_text(encoding="utf-8")

# 4a) funcion auxiliar: es la variante puntual?
old = "bool _cmClosedByOperator = false;\n"
new = old + r"""
/// npuntoCerO: true solo en la variante "puntual" (la marca la pone el parche de Rust).
bool _npcPuntual() => bind.mainGetHardOption(key: 'npc-puntual') == 'Y';
"""
s = reemplazar_una_vez(s, old, new, "server_page: funcion auxiliar")

# 4b) pestana: no mostrar el nombre ni el ID de quien conecta mientras no se acepta
old = "                        child: label),\n"
new = "                        child: (_npcPuntual() && !(client?.authorized ?? false))\n                            ? Text('npuntoCerO Soporte')\n                            : label),\n"
s = reemplazar_una_vez(s, old, new, "server_page: etiqueta de la pestana")

# 4c) tarjeta de conexion: solo una frase mientras no se acepta
ini = "Widget buildConnectionCard(Client client) {"
fin = "class _AppIcon extends StatelessWidget {"
assert s.count(ini) == 1 and s.count(fin) == 1, (s.count(ini), s.count(fin))
i = s.index(ini); j = s.index(fin)
assert i < j
nueva_tarjeta = r"""Widget buildConnectionCard(Client client) {
  return Consumer<ServerModel>(
    builder: (context, value, child) {
      // npuntoCerO: en la variante puntual, mientras no se acepta, solo se ve una frase.
      final npcMinimal = _npcPuntual() && !client.authorized;
      return Column(
        mainAxisAlignment: MainAxisAlignment.start,
        crossAxisAlignment: CrossAxisAlignment.start,
        key: ValueKey(client.id),
        children: [
          Offstage(offstage: npcMinimal, child: _CmHeader(client: client)),
          npcMinimal ||
                  client.type_() == ClientType.file ||
                  client.type_() == ClientType.portForward ||
                  client.type_() == ClientType.terminal ||
                  client.disconnected
              ? Offstage()
              : _PrivilegeBoard(client: client),
          if (npcMinimal)
            Expanded(
              child: Center(
                child: Padding(
                  padding: EdgeInsets.symmetric(horizontal: 12.0),
                  child: Text(
                    'npuntoCerO Soporte solicita conectarse a tu equipo',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
                  ),
                ),
              ),
            ),
          if (npcMinimal)
            _CmControlPanel(client: client)
          else
            Expanded(
              child: Align(
                alignment: Alignment.bottomCenter,
                child: _CmControlPanel(client: client),
              ),
            ),
        ],
      ).paddingSymmetric(vertical: 4.0, horizontal: 8.0);
    },
  );
}

"""
s = s[:i] + nueva_tarjeta + s[j:]

# 4d) botones: un solo "Aceptar" (acepta y eleva) y un "Rechazar" pequeno y discreto
old = "    final showAccept = model.approveMode != 'password';\n"
new = old + r"""    if (_npcPuntual()) {
      return Column(
        mainAxisAlignment: MainAxisAlignment.end,
        children: [
          buildButton(
            context,
            color: MyTheme.accent,
            onClick: () {
              handleAccept(context);
              if (showElevation) {
                handleElevate(context);
              }
              windowManager.minimize();
            },
            text: 'Aceptar',
            textColor: Colors.white,
          ),
          TextButton(
            onPressed: () => checkClickTime(client.id, handleDisconnect),
            style: TextButton.styleFrom(
              minimumSize: Size.zero,
              padding: EdgeInsets.symmetric(horizontal: 6, vertical: 2),
              tapTargetSize: MaterialTapTargetSize.shrinkWrap,
            ),
            child: Text(
              'Rechazar',
              style: TextStyle(fontSize: 10, color: Colors.grey),
            ),
          ),
        ],
      ).marginOnly(bottom: buttonBottomMargin);
    }
"""
s = reemplazar_una_vez(s, old, new, "server_page: botones")

sp.write_text(s, encoding="utf-8")
print("Parche soporte puntual aplicado.")
