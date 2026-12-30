
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

'''
V.T.R v1.4 (Vitrina)
Visor universal de imágenes multi-formato: ráster, vector, animadas y JXL.
Requiere: pip install PyQt5 pillow pillow-jxl
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Antes de tocar nada, sepa cómo está armado, porque el giro no es un adorno encima
del visor: es parte del flujo de trabajo y así está escrito.

El giro va en pasos de noventa grados y se acumula: cuatro pulsaciones dan la
vuelta completa y vuelven a cero. No hay ángulo libre ni interpolación, porque
una foto torcida se corrige a escuadra, no a ojo.

   • Flecha arriba: gira noventa grados a la izquierda.
   • Flecha abajo: gira noventa grados a la derecha.
   • La tecla R devuelve a cero grados, sin recargar el archivo.
   • Las flechas horizontales siguen siendo navegación: no se mezclan.

La rotación es un estado de la ventana, no del ítem suelto. Se conserva entre las
imágenes de un mismo lote —así una tanda entera de fotos de cabeza se corrige con
una sola pulsación y no cuarenta— y se reinicia al cargar una lista nueva o al
vaciar. El origen de rotación se fija en el centro geométrico de cada ítem, de modo
que la imagen gira sobre sí misma y el encuadre se reajusta solo.

Cómo se lee el estado de una imagen abierta, si luego quiere verificarlo: la barra
de pie muestra el ángulo actual en grados. Cero es la orientación del archivo. Si
el número es noventa o doscientos setenta, el ajuste a ventana intercambia ancho y
alto para que la imagen no se salga. Si es ciento ochenta, la caja no cambia.

Tres rutas distintas y cada una con su mecanismo, todas por el mismo contador:
   • Ráster, JXL y SVG: rotación del ítem dentro de la escena gráfica.
   • GIF y WEBP animados: rotación de cada cuadro ya escalado, sobre el lienzo.
   • Copiar y Guardar: la rotación se hornea en el pixmap de salida.

El guardado acepta cualquier extensión escribible por Qt, incluido el comodín
Todos (*.*). Sin extensión, cae a PNG. El nombre sugerido lleva el sufijo _girada
para no pisar el original, y Ctrl+Shift+S sobrescribe con confirmación previa.
Una animada guardada como GIF o WEBP se reescribe cuadro por cuadro, girada y a
resolución original, conservando duración y bucle.

Teclas, en resumen:
   Ctrl+O   Abrir archivos
   Ctrl+F   Abrir carpeta
   Flechas ← →  Anterior y siguiente
   Flechas ↑ ↓  Girar izquierda y derecha
   R        Reiniciar rotación
   Espacio  Pausa y reanudación de animadas
   Rueda    Zoom, con más y menos
   0        Ajustar a ventana
   1        Tamaño real
   Ctrl+C   Copiar al portapapeles, ya girada
   Ctrl+S   Guardar girada, en el formato elegido
   Ctrl+Shift+S  Sobrescribir el original
   Ctrl+L   Vaciar
   Tab      Ocultar y mostrar la interfaz, doble clic también
   F11      Pantalla completa
   Esc      Salir de pantalla completa, mostrar interfaz o cerrar
   F1       Ayuda

Notas de comportamiento, para que no sorprendan a quien depure:
   • El JXL se decodifica con pillow-jxl y se entrega escalado al tamaño del
     recuadro; además marca el modo animado, por lo que los botones de zoom quedan
     deshabilitados aunque la imagen sea fija.
   • Si una animada no se puede reescribir con Pillow, el guardado cae al cuadro
     fijo girado en vez de fallar.
   • Sobrescribir un JXL escribe un PNG al lado, porque Qt no lo codifica.
   • Al soltar varios archivos, la lista se recarga en cada iteración del bucle de
     arrastre; el resultado es correcto, el trabajo se repite.
   • Un SVG sin dimensiones intrínsecas se rechaza al abrir.

Desarrollado por: Cristian M. Veliz Cano
Versión del Soft: v1.4 (V.T.R)
Nombre del Soft: V.T.R v1.4
Visor Universal de Imágenes Multi-Formato
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Alojado en MEGA:
--->>>>>   https://mega.nz/file/X01xBaIb#HQ-Q1GNHjWnDWOj7geHEVFQpcQBCU2ExhWr44tT0_mo
'''
##=========================================================================================
##=========================================================================================
import gzip
import os
import sys
import time
from io import BytesIO

from PyQt5 import QtWidgets, QtGui, QtCore, QtSvg
from PyQt5.QtCore import QByteArray, QRectF, QSize, Qt, QTimer, QThread, pyqtSignal
from PyQt5.QtGui import (QColor, QKeySequence, QPainter, QPixmap, QImage, QIcon, QMovie, QImageReader, QPalette, 
    QDragEnterEvent, QDropEvent, QTransform)
from PyQt5.QtSvg import QGraphicsSvgItem, QSvgRenderer
from PyQt5.QtWidgets import (QApplication, QFileDialog, QFrame, QGraphicsPixmapItem, QGraphicsScene, QGraphicsView, 
	QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QShortcut, QSizePolicy, QStackedWidget, QVBoxLayout, 
    QWidget, QProgressDialog)

from PIL import Image, ImageSequence
import pillow_jxl
from pillow_jxl import Decoder

try:
    from convertidor_svg import DialogoConvertirSVG
except Exception:
    DialogoConvertirSVG = None
##=========================================================================================
##=========================================================================================
## ➜ Ruta absoluta a recursos, sirve en desarrollo y con pyinstaller
class Path_File_Ico():

    @staticmethod
    def resource_path(relative_path):
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)
##=========================================================================================
##=========================================================================================
## ➜ Formatos admitidos
RASTER = (".png", ".jpg", ".jpeg", ".jpe", ".bmp", ".gif", ".webp",
          ".ico", ".tif", ".tiff", ".pbm", ".pgm", ".ppm", ".xpm", ".jxl")
VECTOR = (".svg", ".svgz")
TODOS = RASTER + VECTOR

FILTRO_ABRIR = ("Imágenes (*.png *.jpg *.jpeg *.jpe *.bmp *.gif *.webp *.ico "
                "*.tif *.tiff *.pbm *.pgm *.ppm *.xpm *.svg *.svgz *.jxl);;"
                "Vector (*.svg *.svgz);;Animadas (*.gif *.webp);;"
                "Ráster (*.png *.jpg *.jpeg *.bmp *.ico *.tif *.tiff *.jxl);;Todos (*)")
##=========================================================================================
##=========================================================================================
## ➜ Extensiones que Qt sabe escribir (y su nombre interno de formato)
FORMATOS = {"png": "PNG", "jpg": "JPG", "jpeg": "JPG", "jpe": "JPG", "jfif": "JPG",
            "bmp": "BMP", "webp": "WEBP", "tif": "TIFF", "tiff": "TIFF",
            "ico": "ICO", "gif": "GIF", "pbm": "PBM", "pgm": "PGM",
            "ppm": "PPM", "xpm": "XPM", "jxl": "JXL"}

QSS = """
QMainWindow, QWidget#Central { background: #0b0b0f; }
QWidget { color: #d7d7e0; font-family: 'Segoe UI','Noto Sans',sans-serif; font-size: 13px; }
QFrame#Barra { background: rgba(11,11,15,220); border-bottom: 1px solid #1e1e2a; }
QLabel#Titulo { font-size: 15px; font-weight: 700; color: #e6c86e; letter-spacing: 1px; }
QLabel#Pie { background: rgba(11,11,15,205); color: #8a8aa0; padding: 4px 10px; }
QPushButton { background: #1a1a24; border: 1px solid #2c2c3c; border-radius: 6px; padding: 6px 12px; }
QPushButton:hover { background: #26263a; }
QPushButton:disabled { color: #4e4e60; border-color: #1c1c28; }
QPushButton#Principal { background: #6b5320; border-color: #a8822f; color: #f8ecc4; }
QPushButton#Principal:hover { background: #8a6b28; }
QPushButton#Flecha {
    background: rgba(0,0,0,150); color: #f0f0f8; border: none;
    border-radius: 26px; font-size: 20px; font-weight: 700;
}
QPushButton#Flecha:hover { background: rgba(80,70,40,190); }
QGraphicsView { background: #0b0b0f; border: none; }
QLabel#Anim { background: #0b0b0f; }
QDialog, QMessageBox { background: #14141c; }
QMessageBox QLabel, QDialog QLabel { color: #d7d7e0; }
QMessageBox QPushButton { min-width: 78px; }
QLineEdit, QTextEdit, QPlainTextEdit, QListView, QTreeView, QComboBox {
    background: #0e0e15; color: #d7d7e0; border: 1px solid #2c2c3c; border-radius: 6px;
}
QScrollBar:vertical { background: #0b0b0f; width: 11px; }
QScrollBar::handle:vertical { background: #332a4d; border-radius: 5px; min-height: 26px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
"""

##====================================================================================
# --- Lienzo con zoom y paneo ---
##====================================================================================
class Visor(QGraphicsView):
    def __init__(self, padre=None):
        super().__init__(padre)
        self.escena = QGraphicsScene(self)
        self.setScene(self.escena)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setBackgroundBrush(QColor("#0b0b0f"))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAlignment(Qt.AlignCenter)
        self.item = None
        self.ajustando = True
        self.al_doble_clic = None

    def mostrar(self, item):
        self.escena.clear()
        self.escena.setSceneRect(QRectF())      # limpia el rectángulo acumulado
        self.item = item
        self.escena.addItem(item)
        item.setPos(0, 0)                        # origen fijo, nada de arrastres
        item.setTransformOriginPoint(item.boundingRect().center())   # gira sobre su propio centro
        self.escena.setSceneRect(self._rect_item())
        self.ajustar()
        QTimer.singleShot(0, self.ajustar)       # segundo pase, ya con geometría real

    def limpiar(self):
        self.escena.clear()
        self.escena.setSceneRect(QRectF())
        self.item = None
        self.resetTransform()
        self.ajustando = True

    def girar(self, grados):
        if self.item is None:
            return
        self.item.setRotation(grados % 360)
        self.ajustar()                           # re-encaja el rectángulo ya rotado

    def _rect_item(self):
        r = self.item.sceneBoundingRect()
        if r.isEmpty():                          # SVG sin width/height intrínsecos
            r = QRectF(0, 0, 1200, 1200)
        return r

    def ajustar(self):
        if self.item is None:
            return
        self.ajustando = True
        r = self._rect_item()
        self.escena.setSceneRect(r)              # la escena SIEMPRE mide lo que el ítem
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.fitInView(r, Qt.KeepAspectRatio)
        self.centerOn(r.center())

    def tamano_real(self):
        if self.item is None:
            return
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.resetTransform()
        self.centerOn(self._rect_item().center())
        self.ajustando = False

    def zoom(self, factor):
        if self.item is None:
            return
        if self.transform().m11() * factor < 0.02:
            return
        if self.transform().m11() * factor > 40.0:
            return
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scale(factor, factor)
        self.ajustando = False

    def showEvent(self, evento):
        super().showEvent(evento)
        if self.ajustando and self.item is not None:
            QTimer.singleShot(0, self.ajustar)

    def wheelEvent(self, evento):
        if self.item is None:
            return
        self.zoom(1.25 if evento.angleDelta().y() > 0 else 1 / 1.25)

    def mouseDoubleClickEvent(self, evento):
        if self.al_doble_clic:
            self.al_doble_clic()
        super().mouseDoubleClickEvent(evento)

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if self.ajustando and self.item is not None:
            self.ajustar()


# ============================================================
# WORKERS PARA THREADS (Anti-congelamiento)
# ============================================================
class ConvertirAJXLWorker(QThread):
    """Worker para convertir imágenes a JXL sin bloquear la UI"""
    progreso = pyqtSignal(int, int)      # (actual, total)
    completado = pyqtSignal(list)        # [rutas_convertidas]
    error = pyqtSignal(str)              # mensaje_error
    cancelado = pyqtSignal()
    
    def __init__(self, rutas_imagenes, carpeta_salida=None):
        super().__init__()
        self.rutas_imagenes = rutas_imagenes if isinstance(rutas_imagenes, list) else [rutas_imagenes]
        self.carpeta_salida = carpeta_salida
        self._cancelar = False
        
    def cancelar(self):
        self._cancelar = True
        
    def run(self):
        rutas_convertidas = []
        total = len(self.rutas_imagenes)
        
        for idx, ruta in enumerate(self.rutas_imagenes):
            if self._cancelar:
                self.cancelado.emit()
                return
                
            try:
                # Determinar ruta de salida
                if self.carpeta_salida:
                    fpath, fname = os.path.split(self.carpeta_salida)
                    ruta_salida = os.path.join(fpath, fname)
                else:
                    ruta_salida = os.path.splitext(ruta)[0] + ".jxl"
                
                # Abrir y convertir
                with Image.open(ruta) as img:
                    img.load()
                    if img.mode not in ("RGB", "RGBA"):
                        img = img.convert("RGBA")

                    img.save(ruta_salida, format="JXL", lossless=True)
                    
                rutas_convertidas.append(ruta_salida)
                self.progreso.emit(idx + 1, total)
                
            except Exception as e:
                self.error.emit(f"Error en {os.path.basename(ruta)}: {str(e)}")
                return
                
        self.completado.emit(rutas_convertidas)


##====================================================================================
# --- Ventana principal ---
##====================================================================================
class Vitrina(QMainWindow):
    def __init__(self, ruta_inicial=None):
        super().__init__()
        self.archivos = []
        self.indice = 0
        self.pm_actual = None
        self.svg_actual = None
        self.svg_render = None
        self.movie = None
        self.tam_anim = QSize()
        self.modo_anim = False
        self.chrome = True
        self.es_full = False
        self.rotacion = 0
        self.ruta_imagen = None   ## <<------ JXL CONVERT

        self.timer_ocultar = QTimer(self)
        self.timer_ocultar.setSingleShot(True)
        self.timer_ocultar.timeout.connect(self._ocultar_por_tiempo)
        
        self.timer = QTimer()
        self.timer.timeout.connect(self.siguiente)
        self.timer.start(5000)

        self.paused = False

        self.setWindowTitle("Vitrina (V.T.R._v1.4)")
        #self.resize(1000, 720)
        self.center_on_screen()
        self.Aicon_App = Path_File_Ico.resource_path(os.path.join("Ico", "1.ico"))
        self.setWindowIcon(QIcon(self.Aicon_App))
        self.setStyleSheet(QSS)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)

        self._ui()
        self._atajos()
        self._posicionar()

        if ruta_inicial:
            self.cargar_lista([ruta_inicial])

    ## ---------------------------------------------------------------- UI
    def _ui(self):
        central = QWidget()
        central.setObjectName("Central")
        self.setCentralWidget(central)

        raiz = QVBoxLayout(central)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        self.pila = QStackedWidget()
        raiz.addWidget(self.pila)

        self.visor = Visor()
        self.visor.al_doble_clic = self.alternar_chrome
        self.pila.addWidget(self.visor)

        self.lbl_anim = QLabel()
        self.lbl_anim.setScaledContents(False)     # NO estirar: respetar proporción
        self.lbl_anim.setMinimumSize(1, 1)
        self.lbl_anim.setObjectName("Anim")
        self.lbl_anim.setAlignment(Qt.AlignCenter)
        self.pila.addWidget(self.lbl_anim)

        ## --- capa flotante: barra superior
        self.barra = QFrame(central)
        self.barra.setObjectName("Barra")
        self.barra.setFixedHeight(46)
        cb = QHBoxLayout(self.barra)
        cb.setContentsMargins(10, 5, 10, 5)
        cb.setSpacing(6)

        titulo = QLabel("VITRINA")
        titulo.setObjectName("Titulo")
        cb.addWidget(titulo)
        cb.addSpacing(12)

        b_abrir = QPushButton("Abrir")
        b_abrir.setObjectName("Principal")
        b_abrir.clicked.connect(self.abrir_archivos)
        cb.addWidget(b_abrir)

        b_carpeta = QPushButton("Carpeta")
        b_carpeta.clicked.connect(self.abrir_carpeta)
        cb.addWidget(b_carpeta)

        cb.addSpacing(8)
        self.b_menos = QPushButton("−")
        self.b_menos.clicked.connect(lambda: self.visor.zoom(1 / 1.25))
        cb.addWidget(self.b_menos)

        self.b_mas = QPushButton("+")
        self.b_mas.clicked.connect(lambda: self.visor.zoom(1.25))
        cb.addWidget(self.b_mas)

        self.b_ajustar = QPushButton("Ajustar")
        self.b_ajustar.clicked.connect(lambda: self.visor.ajustar())
        cb.addWidget(self.b_ajustar)

        self.b_real = QPushButton("1:1")
        self.b_real.clicked.connect(lambda: self.visor.tamano_real())
        cb.addWidget(self.b_real)

        cb.addStretch(1)

        self.b_pausa = QPushButton("Pausa")
        self.b_pausa.clicked.connect(self.pausar)
        cb.addWidget(self.b_pausa)

        b_copiar = QPushButton("Copiar")
        b_copiar.clicked.connect(self.copiar)
        cb.addWidget(b_copiar)

        b_guardar = QPushButton("Guardar")
        b_guardar.clicked.connect(self.guardar)
        cb.addWidget(b_guardar)

        self.b_svg = QPushButton("SVG")
        self.b_svg.setToolTip("Convertir la imagen actual a SVG (Ctrl+G)")
        self.b_svg.setEnabled(DialogoConvertirSVG is not None)
        self.b_svg.clicked.connect(self.abrir_convertidor_svg)
        cb.addWidget(self.b_svg)

        b_full = QPushButton("Pantalla")
        b_full.clicked.connect(self.pantalla_completa)
        cb.addWidget(b_full)

        b_ocultar = QPushButton("▣")
        b_ocultar.setToolTip("Ocultar / mostrar todo (Tab)")
        b_ocultar.clicked.connect(self.alternar_chrome)
        cb.addWidget(b_ocultar)

        b_ayuda = QPushButton("?")
        b_ayuda.setFixedWidth(32)
        b_ayuda.clicked.connect(self.ayuda)
        cb.addWidget(b_ayuda)

        ## --- capa flotante: flechas
        self.b_prev = QPushButton("◀", central)
        self.b_prev.setObjectName("Flecha")
        self.b_prev.setFixedSize(52, 52)
        self.b_prev.clicked.connect(self.anterior)

        self.b_next = QPushButton("▶", central)
        self.b_next.setObjectName("Flecha")
        self.b_next.setFixedSize(52, 52)
        self.b_next.clicked.connect(self.siguiente)

        ## --- capa flotante: pie
        self.pie = QWidget(central)
        cp = QHBoxLayout(self.pie)
        cp.setContentsMargins(0, 0, 0, 0)
        self.lbl_info = QLabel("Arrastre imágenes o pulse Abrir (Ctrl+O)")
        self.lbl_info.setObjectName("Pie")
        cp.addWidget(self.lbl_info, 1)
        self.lbl_pos = QLabel("—")
        self.lbl_pos.setObjectName("Pie")
        cp.addWidget(self.lbl_pos)

        self._actualizar_botones()

    def _atajos(self):
        QShortcut(QKeySequence("Ctrl+O"), self, self.abrir_archivos)
        QShortcut(QKeySequence("Ctrl+F"), self, self.abrir_carpeta)
        QShortcut(QKeySequence("Ctrl+S"), self, self.guardar)
        QShortcut(QKeySequence("Ctrl+G"), self, self.abrir_convertidor_svg)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self, self.sobrescribir)
        QShortcut(QKeySequence("Ctrl+C"), self, self.copiar)
        QShortcut(QKeySequence("Ctrl+L"), self, self.vaciar)
        QShortcut(QKeySequence("F11"), self, self.pantalla_completa)
        QShortcut(QKeySequence("F1"), self, self.ayuda)
        QShortcut(QKeySequence("Tab"), self, self.alternar_chrome)
        QShortcut(QKeySequence("Left"), self, self.anterior)
        QShortcut(QKeySequence("Right"), self, self.siguiente)
        QShortcut(QKeySequence("Up"), self, lambda: self.girar(-90))
        QShortcut(QKeySequence("Down"), self, lambda: self.girar(90))
        QShortcut(QKeySequence("R"), self, self.reiniciar_giro)
        QShortcut(QKeySequence("Space"), self, self.pausar)
        QShortcut(QKeySequence("+"), self, lambda: self.visor.zoom(1.25))
        QShortcut(QKeySequence("-"), self, lambda: self.visor.zoom(1 / 1.25))
        QShortcut(QKeySequence("0"), self, lambda: self.visor.ajustar())
        QShortcut(QKeySequence("1"), self, lambda: self.visor.tamano_real())

    ## ----------------------------------------------------------- campos de control
    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key_Escape:
            if self.es_full:
                self.pantalla_completa()

            elif not self.chrome:
                self.alternar_chrome()

            else:
                QApplication.quit()

        elif evento.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self.vaciar()

        else:
            super().keyPressEvent(evento)

    def center_on_screen(self):
        screen = QApplication.primaryScreen().availableGeometry()
        w, h = 1000, 720
        x = (screen.width() - w) // 2
        y = (screen.height() - h) // 2 + 10
        self.setGeometry(x, y, w, h)

    ## ----------------------------------------------------------- colocación
    def _posicionar(self):
        c = self.centralWidget()
        ancho, alto = c.width(), c.height()
        self.barra.setGeometry(0, 0, ancho, 46)
        alto_pie = max(24, self.pie.sizeHint().height())
        self.pie.setGeometry(0, alto - alto_pie, ancho, alto_pie)
        self.b_prev.move(18, alto // 2 - 26)
        self.b_next.move(ancho - 18 - 52, alto // 2 - 26)
        for w in (self.barra, self.pie, self.b_prev, self.b_next):
            w.raise_()

    ## ------------------------------------------------------------- cortina
    def _aplicar_chrome(self):
        ver = self.chrome
        varias = len(self.archivos) > 1
        self.barra.setVisible(ver)
        self.pie.setVisible(ver and self.modo_anim)
        self.b_prev.setVisible(ver and varias)
        self.b_next.setVisible(ver and varias)
        if ver:
            self._posicionar()

    def alternar_chrome(self):
        self.chrome = not self.chrome
        self._aplicar_chrome()

    def _ocultar_por_tiempo(self):
        if self.modo_anim and self.chrome:
            self.chrome = False
            self._aplicar_chrome()

    def _tocar(self):
        if self.modo_anim:
            self.chrome = True
            self._aplicar_chrome()
            self.timer_ocultar.start(3000)

    ## ------------------------------------------------------------- carga
    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()

    def dropEvent(self, evento):
        rutas = [u.toLocalFile() for u in evento.mimeData().urls() if u.isLocalFile()]
        if rutas:
            self.vaciar()
            self.cargar_lista(rutas)

    def abrir_archivos(self):

        rutas, _ = QFileDialog.getOpenFileNames(self, "Abrir imágenes", "", FILTRO_ABRIR)
        if rutas:
            self.vaciar()
            self.cargar_lista(rutas)
            self.paused = True

    def abrir_carpeta(self):

        carpeta = QFileDialog.getExistingDirectory(self, "Abrir carpeta")
        if not carpeta:
            return
        self.vaciar()
        rutas = [os.path.join(carpeta, n) for n in sorted(os.listdir(carpeta))
                 if n.lower().endswith(TODOS)]
        if rutas:
            self.cargar_lista(rutas)
            self.paused = True

        else:
            self.lbl_info.setText("La carpeta no contiene imágenes compatibles.")

    def cargar_lista(self, rutas):
        limpias = [r for r in rutas if os.path.isfile(r) and r.lower().endswith(TODOS)]
        if not limpias:
            self.lbl_info.setText("Nada que cargar: formato no compatible.")
            return
        self.archivos = limpias
        self.indice = 0
        self.rotacion = 0
        self.cargar(0)

    def cargar(self, indice):
        if not self.archivos:
            return

        self.indice = indice % len(self.archivos)
        ruta = self.archivos[self.indice]
        ext = os.path.splitext(ruta)[1].lower()

        self._soltar_anim()
        self.pm_actual = None
        self.svg_actual = None
        self.svg_render = None
        self.modo_anim = False

        if ext in VECTOR:
            self._cargar_svg(ruta)

        elif ext.lower().endswith('.jxl'):
            pixmap = self.load_from_jxl(ruta)

        elif self._es_animada(ruta):            
            if not self._cargar_anim(ruta):
                self._cargar_raster(ruta)
        else:
            self._cargar_raster(ruta)

        self.lbl_pos.setText(f"{self.indice + 1} / {len(self.archivos)}")
        nombre = os.path.basename(ruta)
        self.actualice_title()

        if self.modo_anim:
            if ext.lower().endswith('.gif'):
                self.paused = ""
                self.timer.stop()

                ruta = self.archivos[self.indice]
                fpath, fname = os.path.split(ruta)

                total = len(self.archivos)
                status = f"Vitrina (V.T.R._v1.4) — {fname} || {self.indice+1}/{total}"
                self.setWindowTitle(f"{status}")
                self.paused = False

                self.chrome = False
                self._aplicar_chrome()
                self.timer_ocultar.start(3000)

            elif ext.lower().endswith('.jxl'):
                self.paused = True
                self.chrome = False
                self._aplicar_chrome()
                self.timer_ocultar.start(3000)

        else:
            self.paused = True
            self.chrome = True
            self._aplicar_chrome()
            self.actualice_title()

        self._actualizar_botones()

    def _es_animada(self, ruta):
        if os.path.splitext(ruta)[1].lower() not in (".gif", ".webp"):
            return False
        lector = QImageReader(ruta)
        return bool(lector.supportsAnimation())

    def _cargar_anim(self, ruta):
        movie = QMovie(ruta)
        if not movie.isValid():
            return False
        movie.setCacheMode(QMovie.CacheAll)
        movie.jumpToFrame(0)
        self.tam_anim = movie.currentPixmap().size()
        if self.tam_anim.isEmpty():
            return False

        self.movie = movie
        self.modo_anim = True
        self.lbl_anim.setMovie(movie)
        self.pila.setCurrentWidget(self.lbl_anim)
        movie.frameChanged.connect(self._aplicar_giro_anim)
        self._ajustar_anim()
        movie.start()
        self._aplicar_giro_anim()

        self.lbl_info.setText(f"{self.tam_anim.width()} × {self.tam_anim.height()} px · animada")
        return True

    def _cargar_raster(self, ruta):
        pixmap = QPixmap(ruta)
        if pixmap.isNull():
            self._fallo(ruta, "formato no reconocido o archivo dañado")
            return
        self.pm_actual = pixmap
        self.pila.setCurrentWidget(self.visor)
        self.visor.mostrar(QGraphicsPixmapItem(pixmap))
        self.visor.setAlignment(Qt.AlignCenter)
        self.visor.girar(self.rotacion)
        self.lbl_info.setText(f"{pixmap.width()} × {pixmap.height()} px · fija")

    def _cargar_svg(self, ruta):
        try:
            with open(ruta, "rb") as f:
                datos = f.read()
            if datos[:2] == b"\x1f\x8b":
                datos = gzip.decompress(datos)
        except Exception as e:
            self._fallo(ruta, str(e))
            return

        render = QSvgRenderer(QByteArray(datos))
        if not render.isValid():
            self._fallo(ruta, "SVG inválido o vacío")
            return

        self.svg_actual = datos
        self.svg_render = render
        item = QGraphicsSvgItem()
        item.setSharedRenderer(render)
        if item.boundingRect().isEmpty():
            self._fallo(ruta, "SVG sin dimensiones intrínsecas")
            return
        self.pila.setCurrentWidget(self.visor)
        self.visor.mostrar(item)
        self.visor.setAlignment(Qt.AlignCenter)
        self.visor.girar(self.rotacion)

        tam = render.defaultSize()
        self.lbl_info.setText(f"{tam.width()} × {tam.height()} px · vector" if not tam.isEmpty() else "vector")

    def _soltar_anim(self):
        if self.movie is not None:
            self.movie.stop()
            self.lbl_anim.clear()
            self.lbl_anim.setMovie(None)
            self.movie = None
        self.tam_anim = QSize()

    def _ajustar_anim(self):
        if self.movie is None or self.tam_anim.isEmpty():
            return
        ancho, alto = self.tam_anim.width(), self.tam_anim.height()
        if self.rotacion in (90, 270):            # girada: el alto manda
            ancho, alto = alto, ancho
        d = self.lbl_anim.size()
        esc = min(d.width() / ancho, d.height() / alto, 8.0)
        esc = max(esc, 0.05)
        destino = QSize(max(1, int(self.tam_anim.width() * esc)),
                    max(1, int(self.tam_anim.height() * esc)))
        if self.movie.scaledSize() != destino:
            self.movie.setScaledSize(destino)
            self._aplicar_giro_anim()

    def _aplicar_giro_anim(self, *_):
        if not self.modo_anim or self.movie is None:
            return
        pm = self.movie.currentPixmap()
        if pm.isNull():
            return
        if self.rotacion % 360:
            pm = pm.transformed(QTransform().rotate(self.rotacion), Qt.SmoothTransformation)
        self.lbl_anim.setPixmap(pm)

    def _fallo(self, ruta, motivo):
        self.visor.limpiar()
        self.pila.setCurrentWidget(self.visor)
        self.lbl_info.setText(f"No se pudo abrir {os.path.basename(ruta)} — {motivo}")

    def _actualizar_botones(self):
        hay = bool(self.archivos)
        varias = len(self.archivos) > 1
        fijas = hay and not self.modo_anim
        for b in (self.b_prev, self.b_next):
            b.setEnabled(varias)
        for b in (self.b_menos, self.b_mas, self.b_ajustar, self.b_real):
            b.setEnabled(fijas)
        self.b_pausa.setEnabled(self.modo_anim)

    ## --------------------------------------------------------- navegación
    def siguiente(self):

        if len(self.archivos) > 1:
            self.visor.setAlignment(Qt.AlignCenter)
            self.cargar(self.indice + 1)

    def anterior(self):

        if len(self.archivos) > 1:
            self.visor.setAlignment(Qt.AlignCenter)
            self.cargar(self.indice - 1)

    def pausar(self):

        if self.movie is None:
            self.pausar_im()
            return

        else:

            self.lbl_info.setText("")
            self.lbl_info.setText((f"{self.tam_anim.width()} × {self.tam_anim.height()} px ."))
            anim = ""

            if self.movie.state() == QMovie.Running:
                anim = " · Seguir"
                self.movie.setPaused(True)
                self.b_pausa.setText("Seguir")
                self.lbl_info.setText(self.lbl_info.text() + anim)
            else:
                anim = " · en pausa"
                self.movie.setPaused(False)
                self.b_pausa.setText("Pausa")
                self.lbl_info.setText(self.lbl_info.text() + anim)

        self._tocar()

    def pausar_im(self):

        ruta = self.archivos[self.indice]
        fpath, fname = os.path.split(ruta)

        total = len(self.archivos)

        ext = os.path.splitext(ruta)[1].lower().lstrip(".")
        formato = FORMATOS.get(ext)

        status = f"Vitrina (V.T.R._v1.4) — {fname} || Automatico:  " if self.timer.isActive() else "⏸"

        if self.timer.isActive():
            self.paused = False
            self.timer.stop()

            self.setWindowTitle(f"{status} [{formato}] {self.indice+1}/{total} | {self.paused}")

        else:
            self.paused = True
            self.timer.start(5000)
            self.siguiente()

    def _aplicar_rotacion(self):
        if self.modo_anim and self.movie is not None:
            self._ajustar_anim()
            self._aplicar_giro_anim()
        else:
            self.visor.girar(self.rotacion)
        self.lbl_info.setText(f"Rotación: {self.rotacion}°")
        self._tocar()

    def girar(self, grados):
        if not self.archivos:
            return
        self.rotacion = (self.rotacion + grados) % 360
        self._aplicar_rotacion()

    def reiniciar_giro(self):
        if not self.archivos or self.rotacion == 0:
            return
        self.rotacion = 0
        self._aplicar_rotacion()

    ## --------------------------------------------------------- rasterizar
    def _rasterizar(self):
        pixmap = self._rasterizar_base()
        if pixmap is None or pixmap.isNull():
            return None
        if self.rotacion % 360:
            pixmap = pixmap.transformed(QTransform().rotate(self.rotacion), Qt.SmoothTransformation)
        return pixmap

    def _rasterizar_base(self):
        if self.modo_anim and self.movie is not None:
            return self.movie.currentPixmap()
        if self.pm_actual is not None:
            return self.pm_actual
        if self.svg_actual is None:
            return None

        render = QSvgRenderer(QByteArray(self.svg_actual))
        if not render.isValid():
            return None
        tam = render.defaultSize()
        if tam.isEmpty():
            tam = QSize(1400, 1400)
        if max(tam.width(), tam.height()) > 4000:
            tam.scale(4000, 4000, Qt.KeepAspectRatio)

        pixmap = QPixmap(tam)
        pixmap.fill(Qt.transparent)
        p = QPainter(pixmap)
        p.setRenderHint(QPainter.Antialiasing)
        render.render(p, QRectF(pixmap.rect()))
        p.end()
        return pixmap

    ## ------------------------------------------------------------ salidas
    def _guardar_animada(self, ruta, formato):
        """Reescribe la animación completa, girada y a resolución original."""
        try:
            with Image.open(self.archivos[self.indice]) as src:
                giro = {90: Image.Transpose.ROTATE_270,
                        180: Image.Transpose.ROTATE_180,
                        270: Image.Transpose.ROTATE_90}.get(self.rotacion % 360)
                cuadros, duraciones = [], []
                for cuadro in ImageSequence.Iterator(src):
                    img = cuadro.convert("RGBA")
                    if giro is not None:
                        img = img.transpose(giro)
                    if formato == "GIF":                        
                        img = img.convert("P", palette=Image.Palette.ADAPTIVE)
                    cuadros.append(img)
                    duraciones.append(cuadro.info.get("duration", 100))
                if not cuadros:
                    return False
                opciones = dict(save_all=True, append_images=cuadros[1:],
                                duration=duraciones, loop=src.info.get("loop", 0))
                if formato == "WEBP":
                    cuadros[0].save(ruta, "WEBP", **opciones, quality=95)
                else:
                    cuadros[0].save(ruta, "GIF", **opciones, disposal=2)
            return True
        except Exception as e:
            print(f"Error guardando animada girada: {e}")
            return False

    def _escribir(self, ruta, formato):
        if self.modo_anim and self.movie is not None and formato in ("GIF", "WEBP"):
            if self._guardar_animada(ruta, formato):
                return True
        pixmap = self._rasterizar()
        if pixmap is None or pixmap.isNull():
            return False
        if formato == "JPG":
            plano = QPixmap(pixmap.size())
            plano.fill(QColor("white"))
            p = QPainter(plano)
            p.drawPixmap(0, 0, pixmap)
            p.end()
            pixmap = plano

        return bool(pixmap.save(ruta, formato))

    def guardar(self):
        if not self.archivos:
            return
        origen = self.archivos[self.indice]
        ext_origen = os.path.splitext(origen)[1].lower().lstrip(".")
        base = os.path.splitext(os.path.basename(origen))[0]
        sufijo = "_girada" if self.rotacion % 360 else ""
        sugerido = f"{base}{sufijo}.{ext_origen or 'png'}"
        filtros = ("Todos (*.*);;PNG (*.png);;JPG (*.jpg *.jpeg);;WEBP (*.webp);;"
                   "BMP (*.bmp);;TIFF (*.tif *.tiff);;GIF (*.gif);;ICO (*.ico);;"
                   "PBM/PGM/PPM (*.pbm *.pgm *.ppm);;XPM (*.xpm);;JXL (*.jxl)")
        ruta, _ = QFileDialog.getSaveFileName(self, "Guardar como", sugerido, filtros)
        if not ruta:
            return

        ext = os.path.splitext(ruta)[1].lower().lstrip(".")
        if not ext:                              # sin extensión: PNG por defecto
            ext = "png"
            ruta = ruta + ".png"
            

        formato = FORMATOS.get(ext)
        if formato is None:
            QMessageBox.critical(self, "Guardar", f"Extensión no escribible: .{ext}")
            return

        if formato == "JXL":
            self.convertir_a_jxl(ruta)

        else:

            if self._escribir(ruta, formato):
                self.lbl_info.setText(f"Guardado: {os.path.basename(ruta)}")
                QMessageBox.information(self, "Guardar", f"Guardado Exitoso: {os.path.basename(ruta)}")
            else:
                QMessageBox.critical(self, "Guardar", "No se pudo escribir el archivo.")
        
        self._tocar()

    def sobrescribir(self):
        if not self.archivos:
            return
        origen = self.archivos[self.indice]
        ext = os.path.splitext(origen)[1].lower().lstrip(".")
        formato = FORMATOS.get(ext)
        destino = origen
        if formato is None:                      # JXL y demás: se escribe PNG al lado
            destino = os.path.splitext(origen)[0] + ".png"
            formato = "PNG"
        if QMessageBox.question(
                self, "Sobrescribir",
                f"¿Reemplazar {os.path.basename(destino)} por la imagen girada?",
                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        if self._escribir(destino, formato):
            if destino != origen:
                self.archivos[self.indice] = destino
            self.lbl_info.setText(f"Sobrescrito: {os.path.basename(destino)}")
            QMessageBox.information(self, "Sobrescrito", f"Sobrescrito Exitoso: {os.path.basename(destino)}")
        else:
            QMessageBox.critical(self, "Sobrescribir", "No se pudo escribir el archivo.")
        self._tocar()

    def copiar(self):
        pixmap = self._rasterizar()
        if pixmap is None or pixmap.isNull():
            return
        QApplication.clipboard().setPixmap(pixmap)
        self.lbl_info.setText("Imagen copiada al portapapeles.")
        self._tocar()

    def vaciar(self):
        self._soltar_anim()
        self.archivos = []
        self.indice = 0
        self.pm_actual = None
        self.svg_actual = None
        self.svg_render = None
        self.modo_anim = False
        self.rotacion = 0
        self.visor.limpiar()
        self.pila.setCurrentWidget(self.visor)
        self.lbl_info.setText("Arrastre imágenes o pulse Abrir (Ctrl+O)")
        self.lbl_pos.setText("—")
        self.setWindowTitle("Vitrina (V.T.R._v1.4)")
        self.chrome = True
        self._aplicar_chrome()
        self._actualizar_botones()
        self.limpiar()

    ## ------------------------------------------------------------ ventana
    def pantalla_completa(self):
        self.es_full = not self.es_full
        if self.es_full:
            self.showFullScreen()
        else:
            self.showNormal()
        self._tocar()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self._posicionar()
        if self.modo_anim:
            self._ajustar_anim()

    def mouseMoveEvent(self, evento):
        super().mouseMoveEvent(evento)
        self._tocar()

    def mouseDoubleClickEvent(self, evento):
        self.alternar_chrome()

    def ayuda(self):
        QMessageBox.information(
            self, "Teclas",
            "Ctrl+O   Abrir archivos\n"
            "Ctrl+F   Abrir carpeta\n"
            "← →      Anterior / siguiente\n"
            "↑ ↓      Girar 90° a la izquierda / derecha\n"
            "R        Reiniciar rotación (0°)\n"
            "Espacio  Pausa / reanudar animación\n"
            "Rueda    Zoom  (+ / −)\n"
            "0        Ajustar a ventana\n"
            "1        Tamaño real\n"
            "Ctrl+C   Copiar al portapapeles\n"
            "Ctrl+S   Guardar girada, en el formato que elija (*.*)\n"
            "Ctrl+Shift+S  Sobrescribir el original girado\n"
            "Ctrl+L   Vaciar\n"
            "Tab      Ocultar / mostrar todo (doble clic también)\n"
            "F11      Pantalla completa (Esc para salir)\n"
            "Esc      Cerrar\n"
            "F1       Esta ayuda\n"
'''
Desarrollado por: 👉 Cristian M. Veliz Cano ✔
Versión del Soft: 👉 v1.4 (V.T.R)
Nombre del Soft: ✨ V.T.R v1.4 ✨
✨ Visor Universal de Imágenes Multi-Formato ✨
'''
            "\nLas animadas ocultan todo solas y vuelven al mover el ratón.")

##=========================================================================================
# MÉTODO PARA CARGAR JXL (NUEVO - INTEGRACIÓN DEL PARCHE)
##=========================================================================================
    def load_from_jxl(self, ruta):
        """Cargar imagen JXL desde archivo"""
        try:
            with open(ruta, "rb") as archivo:
                datos_jxl = archivo.read()
            
            # Reutilizar el método de bytes
            return self._load_jxl_from_bytes(datos_jxl)
                
        except Exception as e:
            print(f"Error cargando JXL archivo: {e}")
        return None
    
    def _load_jxl_from_bytes(self, blob_data):
        """Cargar JXL desde bytes (BLOB) - CORREGIDO"""
        try:
            from pillow_jxl import Decoder
            
            decoder = Decoder(parallel=True)
            info, pixels = decoder(blob_data)  # blob_data es bytes, no string
            
            if info.mode not in ("RGB", "RGBA", "L", "LA"):
                raise ValueError(f"Modo JXL no soportado: {info.mode}")
            
            imagen = Image.frombytes(info.mode, (info.width, info.height), pixels)
            
            # Convertir a PNG en memoria
            buffer = BytesIO()
            imagen.save(buffer, format="PNG")
            datos_png = buffer.getvalue()
            
            pixmap = QPixmap()
            if pixmap.loadFromData(datos_png, "PNG"):
                if pixmap and not pixmap.isNull():
                    scaled = pixmap.scaled(
                        self.lbl_anim.width(), self.lbl_anim.height(),
                        Qt.KeepAspectRatio, Qt.SmoothTransformation
                        )

                    self.modo_anim = True
                    self._cargar_raster(scaled)
                
        except Exception as e:
            print(f"Error cargando JXL bytes: {e}")
        return None

##=========================================================================================
# CONVERTIR A JXL (POR LOTES + THREAD)
##=========================================================================================
    def convertir_a_jxl(self, ruta):
        """Abre diálogo para combertir la imágenes a JXL"""

        self.ruta_imagen = self.archivos[self.indice]   # <<<---- Origen
        ruta = ruta                                     # <<<---- Salida (Gruardar Como)
        if not ruta:
            return

        if not ruta.lower().endswith(".jxl"):
            ruta += ".jxl"

        self._iniciar_conversion_jxl([self.ruta_imagen], carpeta_salida=ruta)
    
    def _iniciar_conversion_jxl(self, rutas, carpeta_salida):
        """Inicia el thread de conversión con diálogo de progreso"""
        total = len(rutas)
        
        # Crear diálogo de progreso
        self.progress_dialog = QProgressDialog(
            f"Convirtiendo imagen 0 de {total}...",
            "Cancelar",
            0,
            total,
            self
        )
        
        # === OCULTAR EL % DE LA BARRA ===
        # Buscar el QProgressBar interno y desactivar texto
        for child in self.progress_dialog.children():
            if isinstance(child, QtWidgets.QProgressBar):
                child.setTextVisible(False)  # <-- SIN PORCENTAJE
                break

        self.progress_dialog.setWindowTitle("🔄 Convirtiendo a JXL...")
        self.progress_dialog.setStyleSheet("""
            QProgressDialog {
                background-color: #1a1a2e;
                border: 2px solid #00c3ff;
                border-radius: 10px;
            }
            
            QProgressDialog QLabel {
                color: #00eaff;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
                background-color: transparent;
            }
            
            QProgressBar {
                border: 2px solid #00c3ff;
                border-radius: 5px;
                background-color: #0a0a0f;
                text-align: center;
                font-weight: bold;
                font-size: 12px;
                color: #ff0040 !important;  /* <-- Esto fuerza el color del % */
            }
            
            QProgressBar::chunk {
                background-color: qlineargradient(
                    spread:pad, 
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #007c99, 
                    stop:1 #00eaff
                );
                border-radius: 3px;
            }
            
            QPushButton {
                background-color: #101820;
                color: #00eaff;
                border: 2px solid #00c3ff;
                border-radius: 7px;
                padding: 8px 20px;
                font-weight: bold;
                min-width: 80px;
            }
            
            QPushButton:hover {
                background-color: #00c3ff;
                color: #071018;
            }
            
            QPushButton:pressed {
                background-color: #007c99;
            }
        """)
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setValue(0)
        
        # Ajustar tamaño mínimo para que se vea mejor
        self.progress_dialog.setMinimumWidth(400)
        self.progress_dialog.setMinimumHeight(150)
        self.progress_dialog.show()
        
        # Crear y configurar worker
        self.worker_jxl = ConvertirAJXLWorker(rutas, carpeta_salida)
        self.worker_jxl.progreso.connect(self._actualizar_progreso)
        self.worker_jxl.completado.connect(self._conversion_completada)
        self.worker_jxl.error.connect(self._conversion_error)
        self.worker_jxl.cancelado.connect(self._conversion_cancelada)
        self.progress_dialog.canceled.connect(self.worker_jxl.cancelar)
        
        # Iniciar
        self.worker_jxl.start()
    
    def _actualizar_progreso(self, actual, total):
        """Actualiza el diálogo de progreso"""
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.setValue(actual)
            self.progress_dialog.setLabelText(f"Convirtiendo imagen {actual} de {total}...")
            QApplication.processEvents()
    
    def _conversion_completada(self, rutas_convertidas):
        """Maneja la finalización exitosa"""
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()
            
        cantidad = len(rutas_convertidas)
        fpath, fname = os.path.split(rutas_convertidas[0])
        QMessageBox.information(self, "✅ Conversión completada", 
            f"📌 Se convirtieron {cantidad} imagen(es) correctamente.\n\n"
            f"• Almacendas Exitosamente En: → \n{fpath if fpath else 'N/A'}"
        )
        
        self.archivos.append(f"{fpath}/{fname}")
        self.limpiar()
        
    def _conversion_error(self, mensaje):
        """Maneja errores durante la conversión"""
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()
        QMessageBox.critical(self, "❌ Error de conversión", mensaje)
        
    def _conversion_cancelada(self):
        """Maneja cancelación por el usuario"""
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()
        QMessageBox.information(self, "Cancelado", "La conversión fue cancelada.")

    def limpiar(self):        
        self.ruta_imagen = None
        self.paused = False

    def mousePressEvent(self, event=None):

        if self.timer.isActive():
            self.timer.stop()
            self.paused = True
            self.limpiar()
            
        else:
            self.timer.start(5000)
            self.paused = False
            self.limpiar()

    def actualice_title(self):
        ruta = self.archivos[self.indice]
        total = len(self.archivos)
        ext = os.path.splitext(ruta)[1].lower().lstrip(".")
        formato = FORMATOS.get(ext)

        fpath, fname = os.path.split(ruta)

        status = f"Vitrina (V.T.R._v1.4) — {fname} || Automatico:  " if self.timer.isActive() else "⏸"
        self.setWindowTitle(f"{status} [{formato}] {self.indice+1}/{total} | {self.paused}")

    # ---------------------------------------------------------------- convertir a svg
    def abrir_convertidor_svg(self):
        if not self.archivos or DialogoConvertirSVG is None:
            return
        dlg = DialogoConvertirSVG(self, rutas=[self.archivos[self.indice]],
                                  rotacion=self.rotacion)
        dlg.guardados.connect(self._svg_generado)
        dlg.exec_()

    def _svg_generado(self, rutas):
        if not rutas:
            return
        self.lbl_info.setText(f"SVG generado: {os.path.basename(rutas[-1])}")
        self._tocar()

##=========================================================================================
##=========================================================================================
def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else None
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    pal = QPalette()
    pal.setColor(QPalette.Window, QColor("#14141c"))
    pal.setColor(QPalette.WindowText, QColor("#d7d7e0"))
    pal.setColor(QPalette.Base, QColor("#0e0e15"))
    pal.setColor(QPalette.AlternateBase, QColor("#171722"))
    pal.setColor(QPalette.Text, QColor("#d7d7e0"))
    pal.setColor(QPalette.Button, QColor("#1a1a24"))
    pal.setColor(QPalette.ButtonText, QColor("#d7d7e0"))
    pal.setColor(QPalette.ToolTipBase, QColor("#14141c"))
    pal.setColor(QPalette.ToolTipText, QColor("#d7d7e0"))
    pal.setColor(QPalette.Highlight, QColor("#6b5320"))
    pal.setColor(QPalette.HighlightedText, QColor("#f8ecc4"))
    pal.setColor(QPalette.Disabled, QPalette.Text, QColor("#5c5c70"))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor("#5c5c70"))
    app.setPalette(pal)
    ventana = Vitrina(ruta)
    ventana.show()
    sys.exit(app.exec_())

##=========================================================================================
##=========================================================================================

if __name__ == "__main__":

    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)
    QtCore.QCoreApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

    main()

##=========================================================================================
##=========================================================================================