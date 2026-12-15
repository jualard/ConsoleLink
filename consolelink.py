"""ConsoleLink - cambia la entrada del monitor entre la consola y Windows (DDC/CI).

Creado por JualarD. Licencia MIT.
Dependencia: customtkinter  (pip install customtkinter)
"""
import ctypes
import json
import os
import sys
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes

import customtkinter as ctk

VERSION = "2.1.0"
WEB_URL = "https://links.jualard.workers.dev/"
VCP_ENTRADA = 0x60
# Misma ruta que usaba la versión Electron, para conservar tu configuración
RUTA_CONFIG = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                           "consolelink", "config_monitor.json")


# ====================== HARDWARE (DDC/CI) ======================
class PHYSICAL_MONITOR(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("handle", wintypes.HANDLE),
                ("descripcion", wintypes.WCHAR * 128)]


if sys.platform == "win32":
    user32 = ctypes.WinDLL("user32")
    dxva2 = ctypes.WinDLL("dxva2")
    PDWORD = ctypes.POINTER(wintypes.DWORD)
    MONITORENUMPROC = ctypes.WINFUNCTYPE(
        wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
        ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def _firma(funcion, *args):
        funcion.argtypes = args
        funcion.restype = wintypes.BOOL

    _firma(user32.EnumDisplayMonitors, wintypes.HDC,
           ctypes.POINTER(wintypes.RECT), MONITORENUMPROC, wintypes.LPARAM)
    _firma(dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR, wintypes.HMONITOR, PDWORD)
    _firma(dxva2.GetPhysicalMonitorsFromHMONITOR, wintypes.HMONITOR,
           wintypes.DWORD, ctypes.POINTER(PHYSICAL_MONITOR))
    _firma(dxva2.SetVCPFeature, wintypes.HANDLE, wintypes.BYTE, wintypes.DWORD)
    _firma(dxva2.GetVCPFeatureAndVCPFeatureReply, wintypes.HANDLE, wintypes.BYTE,
           PDWORD, PDWORD, PDWORD)
    _firma(dxva2.DestroyPhysicalMonitors, wintypes.DWORD,
           ctypes.POINTER(PHYSICAL_MONITOR))


def _hmonitores():
    encontrados = []

    def callback(hmonitor, _hdc, _rect, _data):
        encontrados.append(hmonitor)
        return True

    user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(callback), 0)
    return encontrados


_cache = None  # monitores ya abiertos; solo los usa el hilo DDC/CI


def liberar_monitores():
    global _cache
    for grupo in _cache or []:
        if grupo:
            dxva2.DestroyPhysicalMonitors(len(grupo), grupo)
    _cache = None


def _abrir_monitores():
    global _cache
    liberar_monitores()
    _cache = []
    for hmonitor in _hmonitores():
        cantidad = wintypes.DWORD()
        grupo = None
        if (dxva2.GetNumberOfPhysicalMonitorsFromHMONITOR(hmonitor, ctypes.byref(cantidad))
                and cantidad.value):
            fisicos = (PHYSICAL_MONITOR * cantidad.value)()
            if dxva2.GetPhysicalMonitorsFromHMONITOR(hmonitor, cantidad.value, fisicos):
                grupo = fisicos
        _cache.append(grupo)


def _con_monitor(indice, accion):
    """Ejecuta la acción sobre un monitor ya abierto."""
    if _cache is None:
        _abrir_monitores()
    if not 0 <= indice < len(_cache):
        raise RuntimeError("Monitor no encontrado.")
    if not _cache[indice]:
        raise RuntimeError("No se pudo acceder al monitor.")
    return accion(_cache[indice][0])


def listar_monitores():
    nombres = []
    _abrir_monitores()
    for i in range(len(_cache)):
        try:
            desc = _con_monitor(i, lambda m: m.descripcion)
        except RuntimeError:
            desc = ""
        nombres.append(f"{i + 1}. {desc or 'Monitor'}")
    return nombres


def cambiar_entrada(indice, valor):
    def accion(m):
        return dxva2.SetVCPFeature(m.handle, VCP_ENTRADA, valor)

    try:
        if _con_monitor(indice, accion):
            return
    except RuntimeError:
        pass
    # El monitor pudo desconectarse o suspenderse: se reabre y se reintenta una vez
    _abrir_monitores()
    if not _con_monitor(indice, accion):
        raise RuntimeError("El monitor rechazó el cambio. Revisa que DDC/CI esté activado.")


def leer_entrada(indice):
    def accion(m):
        tipo, actual, maximo = wintypes.DWORD(), wintypes.DWORD(), wintypes.DWORD()
        ok = dxva2.GetVCPFeatureAndVCPFeatureReply(
            m.handle, VCP_ENTRADA, ctypes.byref(tipo),
            ctypes.byref(actual), ctypes.byref(maximo))
        # El código de entrada va en el byte bajo
        return actual.value & 0xFF if ok else None
    try:
        return _con_monitor(indice, accion)
    except RuntimeError:
        return None


# ====================== CONFIGURACIÓN ======================
def cargar_config():
    try:
        with open(RUTA_CONFIG, encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar_config(datos):
    os.makedirs(os.path.dirname(RUTA_CONFIG), exist_ok=True)
    with open(RUTA_CONFIG, "w", encoding="utf-8") as f:
        json.dump(datos, f)


# ====================== TEXTOS ======================
TEXTOS = {
    "es": {
        "control": "Control", "config": "Ajustes", "info": "Información",
        "control_t": "¿Qué quieres ver?", "control_d": "Un clic y tu monitor cambia de entrada.",
        "consola": "Consola", "consola_d": "Entrada HDMI", "consola_b": "Activar consola",
        "windows": "Windows", "windows_d": "Entrada DisplayPort", "windows_b": "Volver a Windows",
        "activa": "En pantalla", "actual": "Entrada actual: {}", "desconocida": "desconocida",
        "listo": "Listo para cambiar de entrada.", "cambiando": "Cambiando a {}...",
        "hecho": "Ahora en {}.", "error": "Error: {}",
        "primero": "Primero guarda la configuración en Ajustes.",
        "config_t": "Ajustes", "config_d": "Elige el monitor de tu consola y sus códigos DDC/CI.",
        "monitor": "Monitor donde está la consola", "hdmi": "Código de la consola (HDMI)",
        "dp": "Código de Windows (DisplayPort)", "probar": "Probar",
        "consejo": "Si al probar la pantalla cambia, ese es el número correcto.",
        "guardar": "Guardar configuración", "guardado": "Configuración guardada.",
        "invalido": "El código debe ser un número entre 1 y 255.",
        "probando": "Probando el código {}...", "enviado": "Código {} enviado.",
        "info_t": "Guía de uso",
        "guia": [
            ("¿Qué hace?", "Cambia la entrada de tu monitor (de Windows a tu PS5 o Switch, por ejemplo) con un clic, usando DDC/CI."),
            ("Primera configuración", "1. Abre Ajustes.\n2. Elige el monitor donde está conectada la consola.\n3. Pon el monitor manualmente en la entrada de la consola y anota la entrada actual. Escríbela en HDMI y pulsa Probar.\n4. Haz lo mismo con DisplayPort (Windows).\n5. Guarda."),
            ("Si la pantalla queda en negro", "La consola está apagada o no hay señal. Usa los botones físicos del monitor para volver a tu PC."),
        ],
        "creado": "Creado por JualarD", "web": "Web",
    },
    "en": {
        "control": "Control", "config": "Settings", "info": "Info",
        "control_t": "What do you want to see?", "control_d": "One click and your monitor switches input.",
        "consola": "Console", "consola_d": "HDMI input", "consola_b": "Activate console",
        "windows": "Windows", "windows_d": "DisplayPort input", "windows_b": "Back to Windows",
        "activa": "On screen", "actual": "Current input: {}", "desconocida": "unknown",
        "listo": "Ready to switch input.", "cambiando": "Switching to {}...",
        "hecho": "Now on {}.", "error": "Error: {}",
        "primero": "Save your settings first.",
        "config_t": "Settings", "config_d": "Pick your console's monitor and its DDC/CI codes.",
        "monitor": "Monitor the console is on", "hdmi": "Console code (HDMI)",
        "dp": "Windows code (DisplayPort)", "probar": "Test",
        "consejo": "If the screen changes when testing, that's the right number.",
        "guardar": "Save settings", "guardado": "Settings saved.",
        "invalido": "The code must be a number from 1 to 255.",
        "probando": "Testing code {}...", "enviado": "Code {} sent.",
        "info_t": "User guide",
        "guia": [
            ("What does it do?", "Switches your monitor input (from Windows to your PS5 or Switch, for example) in one click, using DDC/CI."),
            ("First setup", "1. Open Settings.\n2. Pick the monitor your console is connected to.\n3. Set the monitor to the console input by hand and note the current input. Type it under HDMI and press Test.\n4. Do the same for DisplayPort (Windows).\n5. Save."),
            ("If the screen goes black", "The console is off or there is no signal. Use the monitor's physical buttons to get back to your PC."),
        ],
        "creado": "Made by JualarD", "web": "Web",
    },
}

# ====================== INTERFAZ ======================
FONDO, PANEL, TARJETA = "#12101f", "#1a1730", "#221e3d"
BORDE, TEXTO, SUAVE = "#342e59", "#f1eefc", "#9d96c4"
VIOLETA, CIAN, ROSA = "#8b6cff", "#35d0e8", "#ff7a9c"


def fuente(tam, peso="normal"):
    return ctk.CTkFont(family="Segoe UI", size=tam, weight=peso)


def recurso(nombre):
    """Ruta de un archivo incluido dentro del .exe."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, nombre)


class ConsoleLink(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=FONDO)
        self.config_app = cargar_config()
        self.idioma = self.config_app.get("idioma", "es")
        if self.idioma not in TEXTOS:
            self.idioma = "es"
        self.hilo = ThreadPoolExecutor(max_workers=1)  # DDC/CI es lento
        self.monitores = []
        self.entrada = None
        self.ocupado = False
        self.vista = "control" if self.configurado() else "config"
        self.mensaje = ("listo", None, SUAVE)

        indice = self.config_app.get("indiceMonitor", 0)
        self.var_monitor = ctk.StringVar()
        self.indice_guardado = indice
        self.var_hdmi = ctk.StringVar(value=str(self.config_app.get("hdmi", "17")))
        self.var_dp = ctk.StringVar(value=str(self.config_app.get("dp", "15")))

        self.title("ConsoleLink")
        self.geometry("900x620")
        self.resizable(False, False)
        if os.path.exists(recurso("icon.ico")):
            self.iconbitmap(recurso("icon.ico"))

        self.dibujar()
        self.tarea(listar_monitores, self.al_listar)

    # ---------- utilidades ----------
    def t(self, clave):
        return TEXTOS[self.idioma][clave]

    def configurado(self):
        return "indiceMonitor" in self.config_app

    def tarea(self, funcion, al_terminar):
        futuro = self.hilo.submit(funcion)

        def revisar():
            if not futuro.done():
                self.after(50, revisar)
                return
            error = futuro.exception()
            al_terminar(None if error else futuro.result(), error)

        self.after(50, revisar)

    def avisar(self, clave, dato=None, color=SUAVE):
        self.mensaje = (clave, dato, color)
        self.pintar_estado()

    def texto_estado(self):
        clave, dato, _ = self.mensaje
        if dato in ("consola", "windows"):
            dato = self.t(dato)
        return self.t(clave).format(dato)

    def pintar_estado(self):
        self.lbl_estado.configure(text=self.texto_estado(), text_color=self.mensaje[2])

    def indice_elegido(self):
        nombre = self.var_monitor.get()
        return self.monitores.index(nombre) if nombre in self.monitores else self.indice_guardado

    # ---------- estructura ----------
    def dibujar(self):
        for hijo in self.winfo_children():
            hijo.destroy()

        lateral = ctk.CTkFrame(self, width=210, corner_radius=0, fg_color=PANEL)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)
        ctk.CTkLabel(lateral, text="ConsoleLink", font=fuente(22, "bold"),
                     text_color=TEXTO).pack(anchor="w", padx=22, pady=(28, 28))

        for clave in ("control", "config", "info"):
            activo = clave == self.vista
            ctk.CTkButton(
                lateral, text=self.t(clave), anchor="w", height=42, corner_radius=10,
                font=fuente(14, "bold" if activo else "normal"),
                fg_color=TARJETA if activo else "transparent", hover_color=TARJETA,
                text_color=TEXTO if activo else SUAVE,
                command=lambda c=clave: self.ir(c)).pack(fill="x", padx=12, pady=3)

        idioma = ctk.CTkSegmentedButton(
            lateral, values=["ES", "EN"], command=self.cambiar_idioma,
            fg_color=FONDO, unselected_color=FONDO, unselected_hover_color=TARJETA,
            selected_color=VIOLETA, selected_hover_color=VIOLETA, text_color=TEXTO)
        idioma.set(self.idioma.upper())
        idioma.pack(side="bottom", padx=12, pady=20, fill="x")

        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(side="left", fill="both", expand=True, padx=30, pady=24)

        self.lbl_estado = ctk.CTkLabel(cuerpo, text="", height=38, corner_radius=10,
                                       fg_color=PANEL, font=fuente(13), wraplength=600)
        self.lbl_estado.pack(side="bottom", fill="x", pady=(14, 0))

        getattr(self, f"vista_{self.vista}")(cuerpo)
        self.pintar_estado()

    def titulo(self, padre, titulo, detalle=None):
        ctk.CTkLabel(padre, text=titulo, font=fuente(26, "bold"),
                     text_color=TEXTO).pack(anchor="w")
        if detalle:
            ctk.CTkLabel(padre, text=detalle, font=fuente(13),
                         text_color=SUAVE).pack(anchor="w", pady=(0, 18))

    # ---------- vistas ----------
    def vista_control(self, padre):
        self.titulo(padre, self.t("control_t"), self.t("control_d"))
        rejilla = ctk.CTkFrame(padre, fg_color="transparent")
        rejilla.pack(fill="both", expand=True)
        rejilla.grid_columnconfigure((0, 1), weight=1, uniform="a")
        rejilla.grid_rowconfigure(0, weight=1)

        for col, (tipo, codigo, color) in enumerate((
                ("consola", self.var_hdmi.get(), VIOLETA),
                ("windows", self.var_dp.get(), CIAN))):
            activa = self.entrada is not None and str(self.entrada) == codigo
            tarjeta = ctk.CTkFrame(rejilla, corner_radius=20, fg_color=TARJETA,
                                   border_width=3 if activa else 1,
                                   border_color=color if activa else BORDE)
            tarjeta.grid(row=0, column=col, sticky="nsew", padx=(0, 8) if col == 0 else (8, 0))
            self.dibujar_icono(tarjeta, tipo, color)
            ctk.CTkLabel(tarjeta, text=self.t(tipo), font=fuente(24, "bold"),
                         text_color=TEXTO).pack()
            ctk.CTkLabel(tarjeta, text=self.t(f"{tipo}_d"), font=fuente(13),
                         text_color=SUAVE).pack()
            ctk.CTkLabel(tarjeta, text=self.t("activa") if activa else " ",
                         font=fuente(13, "bold"), text_color=color).pack(pady=(8, 0))
            ctk.CTkButton(tarjeta, text=self.t(f"{tipo}_b"), height=48, corner_radius=12,
                          fg_color=color, hover_color=TEXTO, text_color=FONDO,
                          font=fuente(15, "bold"),
                          command=lambda x=tipo: self.cambiar(x)
                          ).pack(side="bottom", fill="x", padx=18, pady=18)

        actual = self.entrada if self.entrada is not None else self.t("desconocida")
        ctk.CTkLabel(padre, text=self.t("actual").format(actual), font=fuente(13),
                     text_color=SUAVE).pack(anchor="w", pady=(10, 0))

    def dibujar_icono(self, padre, tipo, color):
        # CTkCanvas no escala solo: aplicamos el escalado de pantalla
        e = ctk.ScalingTracker.get_widget_scaling(self)
        lienzo = ctk.CTkCanvas(padre, width=int(120 * e), height=int(90 * e),
                               bg=TARJETA, highlightthickness=0)
        lienzo.pack(pady=(30, 8))
        if tipo == "consola":  # mando
            lienzo.create_line(38, 45, 82, 45, width=46, capstyle="round", fill=color)
            lienzo.create_line(32, 45, 48, 45, width=5, fill=FONDO)
            lienzo.create_line(40, 37, 40, 53, width=5, fill=FONDO)
            lienzo.create_oval(73, 34, 82, 43, fill=FONDO, outline="")
            lienzo.create_oval(84, 46, 93, 55, fill=FONDO, outline="")
        else:  # ventana
            for x in (32, 63):
                for y in (17, 48):
                    lienzo.create_rectangle(x, y, x + 26, y + 26, fill=color, outline="")
        lienzo.scale("all", 0, 0, e, e)
        if tipo == "consola":
            for item in lienzo.find_all():
                if lienzo.type(item) == "line":
                    lienzo.itemconfigure(item, width=float(lienzo.itemcget(item, "width")) * e)

    def vista_config(self, padre):
        self.titulo(padre, self.t("config_t"), self.t("config_d"))
        caja = ctk.CTkFrame(padre, corner_radius=16, fg_color=TARJETA)
        caja.pack(fill="x")

        def etiqueta(texto):
            ctk.CTkLabel(caja, text=texto, font=fuente(13, "bold"),
                         text_color=TEXTO).pack(anchor="w", padx=20, pady=(16, 6))

        etiqueta(self.t("monitor"))
        ctk.CTkOptionMenu(caja, variable=self.var_monitor, values=self.monitores or ["..."],
                          height=38, fg_color=FONDO, button_color=BORDE,
                          button_hover_color=VIOLETA, dropdown_fg_color=PANEL,
                          command=lambda _: self.leer()).pack(fill="x", padx=20)

        for clave, variable in (("hdmi", self.var_hdmi), ("dp", self.var_dp)):
            etiqueta(self.t(clave))
            fila = ctk.CTkFrame(caja, fg_color="transparent")
            fila.pack(fill="x", padx=20)
            ctk.CTkButton(fila, text=self.t("probar"), width=110, height=38,
                          fg_color=BORDE, hover_color=VIOLETA, text_color=TEXTO,
                          command=lambda v=variable: self.probar(v)).pack(side="right")
            ctk.CTkEntry(fila, textvariable=variable, height=38, fg_color=FONDO,
                         border_color=BORDE, text_color=TEXTO
                         ).pack(side="left", fill="x", expand=True, padx=(0, 10))

        actual = self.entrada if self.entrada is not None else self.t("desconocida")
        ctk.CTkLabel(caja, text=self.t("actual").format(actual), font=fuente(14, "bold"),
                     text_color=CIAN).pack(anchor="w", padx=20, pady=16)

        ctk.CTkLabel(padre, text=self.t("consejo"), font=fuente(12),
                     text_color=SUAVE).pack(anchor="w", pady=8)
        ctk.CTkButton(padre, text=self.t("guardar"), height=46, corner_radius=12,
                      fg_color=VIOLETA, hover_color="#7555f0", font=fuente(15, "bold"),
                      command=self.guardar).pack(side="bottom", fill="x")

    def vista_info(self, padre):
        self.titulo(padre, self.t("info_t"))
        zona = ctk.CTkScrollableFrame(padre, fg_color=TARJETA, corner_radius=16)
        zona.pack(fill="both", expand=True, pady=(14, 0))
        for encabezado, texto in self.t("guia"):
            ctk.CTkLabel(zona, text=encabezado, font=fuente(15, "bold"),
                         text_color=TEXTO).pack(anchor="w", padx=12, pady=(12, 2))
            ctk.CTkLabel(zona, text=texto, font=fuente(13), text_color=SUAVE,
                         justify="left", wraplength=560).pack(anchor="w", padx=12)
        ctk.CTkLabel(zona, text=f"{self.t('creado')}  |  v{VERSION}", font=fuente(13),
                     text_color=TEXTO).pack(anchor="w", padx=12, pady=(24, 8))
        ctk.CTkButton(zona, text=self.t("web"), fg_color=VIOLETA, height=38,
                      command=lambda: webbrowser.open(WEB_URL)
                      ).pack(anchor="w", padx=12, pady=(0, 12))

    # ---------- acciones ----------
    def ir(self, vista):
        self.vista = vista
        self.dibujar()

    def cambiar_idioma(self, valor):
        self.idioma = valor.lower()
        self.config_app["idioma"] = self.idioma
        try:
            guardar_config(self.config_app)
        except OSError:
            pass
        self.dibujar()

    def al_listar(self, nombres, error):
        if error or not nombres:
            self.avisar("error", error or "No se detectaron monitores.", ROSA)
            return
        self.monitores = nombres
        indice = self.indice_guardado if 0 <= self.indice_guardado < len(nombres) else 0
        self.var_monitor.set(nombres[indice])
        self.dibujar()
        self.leer()

    def leer(self):
        if not self.monitores:
            return
        indice = self.indice_elegido() if self.vista == "config" else self.indice_guardado

        def listo(valor, _error):
            if valor != self.entrada:
                self.entrada = valor
                if self.vista != "info":
                    self.dibujar()

        self.tarea(lambda: leer_entrada(indice), listo)

    def codigo(self, variable):
        texto = variable.get().strip()
        if texto.isdecimal() and 1 <= int(texto) <= 255:
            return int(texto)
        self.avisar("invalido", color=ROSA)
        return None

    def enviar(self, indice, valor, antes, despues, dato):
        if self.ocupado:
            return
        self.ocupado = True
        self.avisar(antes, dato)

        def listo(_resultado, error):
            self.ocupado = False
            if error:
                self.avisar("error", error, ROSA)
                return
            self.entrada = valor  # ya sabemos cuál quedó, no hace falta preguntar
            self.mensaje = (despues, dato, CIAN)
            self.dibujar()

        self.tarea(lambda: cambiar_entrada(indice, valor), listo)

    def cambiar(self, tipo):
        if not self.configurado():
            self.avisar("primero", color=ROSA)
            return
        valor = self.codigo(self.var_hdmi if tipo == "consola" else self.var_dp)
        if valor is not None:
            self.enviar(self.indice_guardado, valor, "cambiando", "hecho", tipo)

    def probar(self, variable):
        valor = self.codigo(variable)
        if valor is not None:
            self.enviar(self.indice_elegido(), valor, "probando", "enviado", valor)

    def guardar(self):
        if self.codigo(self.var_hdmi) is None or self.codigo(self.var_dp) is None:
            return
        indice = self.indice_elegido()
        nueva = {"indiceMonitor": indice, "hdmi": self.var_hdmi.get().strip(),
                 "dp": self.var_dp.get().strip(), "idioma": self.idioma}
        try:
            guardar_config(nueva)
        except OSError as error:
            self.avisar("error", error, ROSA)
            return
        self.config_app, self.indice_guardado = nueva, indice
        self.mensaje = ("guardado", None, CIAN)
        self.ir("control")


if __name__ == "__main__":
    if sys.platform != "win32":
        sys.exit("ConsoleLink solo funciona en Windows.")
    # Para que la barra de tareas use el icono de la app y no el de Python
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("com.jualard.consolelink")
    ctk.set_appearance_mode("dark")
    app = ConsoleLink()
    app.mainloop()
    app.hilo.submit(liberar_monitores).result()
