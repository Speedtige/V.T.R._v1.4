
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
convertidor_svg.py — módulo raster→SVG para V.T.R.

Uso desde la Vitrina:
    from convertidor_svg import DialogoConvertirSVG
    dlg = DialogoConvertirSVG(self, rutas=[ruta], rotacion=self.rotacion)
    dlg.guardados.connect(self._svg_generado)
    dlg.exec_()

Prueba suelta:
    python convertidor_svg.py [archivo]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Desarrollado por: Cristian M. Veliz Cano
Versión del Soft: v1.4 (V.T.R ▸ SVG Convert — raster a SVG)
Nombre del Soft: V.T.R ▸ SVG Convert — raster a SVG v1.4
Visor Universal de Imágenes Multi-Formato
"""

import base64
import gzip
import importlib.util
import os
import re
import sys

from PyQt5.QtCore import (QBuffer, QByteArray, QRectF, QSize, Qt, QThread, QTimer, pyqtSignal)
from PyQt5.QtGui import (QColor, QIcon, QImage, QImageReader, QPainter, QPixmap, QTransform)
from PyQt5.QtSvg import QGraphicsSvgItem, QSvgRenderer
from PyQt5.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame, 
	QGraphicsPixmapItem, QGraphicsScene, QGraphicsView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, 
	QMessageBox, QProgressBar, QProgressDialog, QPushButton, QSizePolicy, QSlider, QSpinBox, 
	QSplitter, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

EXT_RASTER = (".png", ".jpg", ".jpeg", ".jpe", ".bmp", ".gif", ".tif", ".tiff",
              ".webp", ".ppm", ".pgm", ".pbm", ".xbm", ".xpm", ".jxl")
MIMES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
         ".jpe": "image/jpeg", ".gif": "image/gif", ".bmp": "image/bmp",
         ".webp": "image/webp", ".tif": "image/tiff", ".tiff": "image/tiff"}

FILTRO_ABRIR = ("Imágenes (*.png *.jpg *.jpeg *.jpe *.bmp *.gif *.webp *.tif "
                "*.tiff *.pbm *.pgm *.ppm *.xpm *.jxl);;Todos (*)")

PLANTILLA_SVG = (
    '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
    '<svg xmlns="http://www.w3.org/2000/svg" '
    'xmlns:xlink="http://www.w3.org/1999/xlink" '
    'width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
    'preserveAspectRatio="xMidYMid meet">\n'
    '  <title>{titulo}</title>\n'
    '  <image x="0" y="0" width="{w}" height="{h}" '
    'preserveAspectRatio="xMidYMid meet" '
    'xlink:href="data:{mime};base64,{b64}" />\n'
    '</svg>\n'
)

RE_SVG_TAG = re.compile(r"<svg\b[^>]*>")

QSS = """
QDialog { background: #14141c; }
QWidget { color: #d7d7e0; font-family: 'Segoe UI','Noto Sans',sans-serif; font-size: 12px; }
QLabel#Sec { color: #e6c86e; font-size: 11px; font-weight: 700; letter-spacing: 1px; }
QLabel#Pie { background: #0b0b0f; color: #8a8aa0; padding: 4px 8px; }
QPushButton { background: #1a1a24; border: 1px solid #2c2c3c; border-radius: 6px; padding: 6px 12px; }
QPushButton:hover { background: #26263a; }
QPushButton:disabled { color: #4e4e60; border-color: #1c1c28; }
QPushButton#Principal { background: #6b5320; border-color: #a8822f; color: #f8ecc4; font-weight: 700; }
QPushButton#Principal:hover { background: #8a6b28; }
QPushButton#Principal:disabled { background: #33301f; border-color: #4a442c; color: #6d6650; }
QGraphicsView, QLabel#Origen { background: #0b0b0f; border: none; }
QLabel#Origen { color: #6a6a80; }
QLineEdit, QTableWidget, QComboBox {
    background: #0e0e15; color: #d7d7e0; border: 1px solid #2c2c3c; border-radius: 6px;
}
QHeaderView::section { background: #14141c; color: #8a8aa0; border: none; padding: 3px; }
QTableWidget { gridline-color: #1c1c28; }
QTabBar::tab { background: #1a1a24; padding: 5px 14px; border-radius: 5px; margin-right: 3px; }
QTabBar::tab:selected { background: #6b5320; color: #f8ecc4; }
QScrollBar:vertical { background: #0b0b0f; width: 11px; }
QScrollBar::handle:vertical { background: #332a4d; border-radius: 5px; min-height: 26px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QSlider::groove:horizontal { height: 4px; background: #2c2c3c; border-radius: 2px; }
QSlider::handle:horizontal { background: #e6c86e; width: 12px; margin: -5px 0; border-radius: 6px; }
QCheckBox { spacing: 6px; }
"""


def vtracer_disponible():
    return importlib.util.find_spec("vtracer") is not None


def cv_disponible():
    return importlib.util.find_spec("cv2") is not None


# ---------------------------------------------------------------- vista
class VistaSVG(QGraphicsView):
    """Visor interno del diálogo, independiente del Visor de la Vitrina."""

    def __init__(self, padre=None):
        super().__init__(padre)
        self.escena = QGraphicsScene(self)
        self.setScene(self.escena)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setBackgroundBrush(QColor("#0b0b0f"))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setAlignment(Qt.AlignCenter)
        self.item = None
        self.ajustando = True

    def mostrar(self, item):
        self.escena.clear()
        self.escena.setSceneRect(QRectF())
        self.item = item
        self.escena.addItem(item)
        item.setPos(0, 0)
        item.setTransformOriginPoint(item.boundingRect().center())
        self.ajustar()
        QTimer.singleShot(0, self.ajustar)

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
        self.ajustar()

    def _rect(self):
        r = self.item.sceneBoundingRect()
        return r if not r.isEmpty() else QRectF(0, 0, 900, 900)

    def ajustar(self):
        if self.item is None:
            return
        self.ajustando = True
        r = self._rect()
        self.escena.setSceneRect(r)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.fitInView(r, Qt.KeepAspectRatio)
        self.centerOn(r.center())

    def zoom(self, factor):
        if self.item is None:
            return
        if not 0.02 < self.transform().m11() * factor < 40.0:
            return
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scale(factor, factor)
        self.ajustando = False

    def wheelEvent(self, ev):
        if self.item is None:
            return
        self.zoom(1.25 if ev.angleDelta().y() > 0 else 1 / 1.25)

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        if self.ajustando and self.item is not None:
            self.ajustar()


# ---------------------------------------------------------------- worker
class ConvertirASVGWorker(QThread):
    progreso = pyqtSignal(int, int)
    completado = pyqtSignal(list)
    error = pyqtSignal(str)
    cancelado = pyqtSignal()
    aviso = pyqtSignal(str)

    def __init__(self, rutas, carpeta_salida=None, modo="embed",
                 comprimir_gzip=False, max_lado=0, precision_color=6,
                 rotacion=0, salida_exacta=None, continuar_errores=True):
        super().__init__()
        self.rutas = rutas if isinstance(rutas, list) else [rutas]
        self.carpeta_salida = carpeta_salida
        self.modo = modo
        self.comprimir_gzip = comprimir_gzip
        self.max_lado = max_lado
        self.precision_color = precision_color
        self.rotacion = rotacion % 360
        self.salida_exacta = salida_exacta
        self.continuar_errores = continuar_errores
        self._cancelar = False

    def cancelar(self):
        self._cancelar = True

    def _ruta_salida(self, ruta):
        if self.salida_exacta:
            return self.salida_exacta
        nombre = os.path.splitext(os.path.basename(ruta))[0] + ".svg"
        if self.carpeta_salida:
            return os.path.join(self.carpeta_salida, nombre)
        return os.path.splitext(ruta)[0] + ".svg"

    def _ruta_libre(self, ruta):
        if not os.path.exists(ruta) or ruta == self.salida_exacta:
            return ruta
        base, ext = os.path.splitext(ruta)
        n = 2
        while os.path.exists(f"{base}_{n}{ext}"):
            n += 1
        return f"{base}_{n}{ext}"

    def _imagen_jxl(self, ruta):
        try:
            from io import BytesIO
            from PIL import Image as PILImage
            import pillow_jxl  # noqa: F401
        except ImportError:
            raise ValueError("JXL requiere pillow-jxl-plugin")
        with open(ruta, "rb") as f:
            with PILImage.open(BytesIO(f.read())) as im:
                im = im.convert("RGBA")
                buf = BytesIO()
                im.save(buf, "PNG")
        img = QImage.fromData(buf.getvalue(), "PNG")
        if img.isNull():
            raise ValueError("JXL ilegible")
        return img

    def _leer(self, ruta):
        ext = os.path.splitext(ruta)[1].lower()

        if ext == ".jxl":
            img = self._imagen_jxl(ruta)
            if self.max_lado > 0 and max(img.width(), img.height()) > self.max_lado:
                img = img.scaled(self.max_lado, self.max_lado,
                                 Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if self.rotacion:
                img = img.transformed(QTransform().rotate(self.rotacion),
                                      Qt.SmoothTransformation)
            buf = QBuffer()
            buf.open(QBuffer.ReadWrite)
            img.save(buf, "PNG")
            return img.width(), img.height(), bytes(buf.data()), "image/png"

        lector = QImageReader(ruta)
        lector.setAutoTransform(True)
        tam = lector.size()
        if not tam.isValid() or tam.isEmpty():
            raise ValueError("no se pudo leer las dimensiones")
        ancho, alto = tam.width(), tam.height()
        reescalar = self.max_lado > 0 and max(ancho, alto) > self.max_lado

        if reescalar or self.rotacion or ext not in MIMES:
            img = lector.read()
            if img.isNull():
                raise ValueError(lector.errorString() or "imagen ilegible")
            if reescalar:
                img = img.scaled(self.max_lado, self.max_lado,
                                 Qt.KeepAspectRatio, Qt.SmoothTransformation)
            if self.rotacion:
                img = img.transformed(QTransform().rotate(self.rotacion),
                                      Qt.SmoothTransformation)
            buf = QBuffer()
            buf.open(QBuffer.ReadWrite)
            img.save(buf, "PNG")
            return img.width(), img.height(), bytes(buf.data()), "image/png"

        with open(ruta, "rb") as f:
            return ancho, alto, f.read(), MIMES[ext]

    def _titulo(self, ruta):
        return (os.path.basename(ruta).replace("&", "&amp;")
                .replace("<", "&lt;").replace(">", "&gt;"))

    def _empaquetar(self, ruta, salida):
        ancho, alto, datos, mime = self._leer(ruta)
        svg = PLANTILLA_SVG.format(
            w=ancho, h=alto, mime=mime, titulo=self._titulo(ruta),
            b64=base64.b64encode(datos).decode("ascii")).encode("utf-8")
        if self.comprimir_gzip:
            svg = gzip.compress(svg, compresslevel=9)
        with open(salida, "wb") as f:
            f.write(svg)

    def _vectorizar(self, ruta, salida):
        if not vtracer_disponible():
            raise RuntimeError("falta la dependencia: pip install vtracer")
        import vtracer

        entrada, temporal = ruta, None
        ancho, alto, datos, _ = self._leer(ruta)
        if self.rotacion or (self.max_lado > 0 and max(ancho, alto) > self.max_lado):
            temporal = salida + ".tmp.png"
            with open(temporal, "wb") as f:
                f.write(datos)
            entrada = temporal
        try:
            vtracer.convert_image_to_svg_py(
                entrada, salida,
                colormode="color", hierarchical="stacked", mode="spline",
                filter_speckle=4,
                color_precision=max(2, min(8, self.precision_color)),
                layer_difference=16, corner_threshold=60,
                length_threshold=4.0, max_iterations=10,
                splice_threshold=45, path_precision=8)
        finally:
            if temporal and os.path.exists(temporal):
                os.remove(temporal)

    def _vectorizar_cv(self, ruta, salida):
        import cv2
        import numpy as np

        with open(ruta, "rb") as f:
            datos = np.frombuffer(f.read(), dtype=np.uint8)
        img = cv2.imdecode(datos, cv2.IMREAD_UNCHANGED)
        if img is None:
            raise ValueError("imagen ilegible")
        if img.ndim == 2:
            img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGRA)
        elif img.shape[2] == 3:
            img = cv2.cvtColor(img, cv2.COLOR_BGR2BGRA)

        alto, ancho = img.shape[:2]
        if self.max_lado > 0 and max(alto, ancho) > self.max_lado:
            f = self.max_lado / max(alto, ancho)
            img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        if self.rotacion == 90:
            img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)
        elif self.rotacion == 180:
            img = cv2.rotate(img, cv2.ROTATE_180)
        elif self.rotacion == 270:
            img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)

        alto, ancho = img.shape[:2]
        bgr = np.ascontiguousarray(img[:, :, :3], dtype=np.float32)
        alfa = img[:, :, 3].astype(np.float32) / 255.0
        muestras = bgr.reshape(-1, 3)

        k = max(2, min(2 ** (self.precision_color - 2), 16))
        k = max(1, min(k, len(muestras)))
        if len(muestras) > 60000:
            rng = np.random.default_rng(0)
            entrenamiento = muestras[rng.choice(len(muestras), 60000, replace=False)]
        else:
            entrenamiento = muestras

        criterio = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0)
        _, _, centros = cv2.kmeans(
            entrenamiento, k, None, criterio, 2, cv2.KMEANS_PP_CENTERS)

        etiquetas = np.empty(len(muestras), dtype=np.int32)
        for i in range(0, len(muestras), 500000):
            bloque = muestras[i:i + 500000]
            dist = ((bloque[:, None, :] - centros[None, :, :]) ** 2).sum(axis=2)
            etiquetas[i:i + 500000] = dist.argmin(axis=1)
        etiquetas = etiquetas.reshape(alto, ancho)

        eps = 0.6 + (8 - self.precision_color) * 0.35
        area_min = max(4.0, (ancho * alto) / 40000.0)
        nucleo = np.ones((3, 3), np.uint8)
        partes = []
        for i in sorted(range(k), key=lambda i: int((etiquetas == i).sum()),
                        reverse=True):
            mascara = (etiquetas == i).astype(np.uint8) * 255
            mascara[alfa < 0.08] = 0
            mascara = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, nucleo)
            mascara = cv2.morphologyEx(mascara, cv2.MORPH_CLOSE, nucleo)
            contornos, _ = cv2.findContours(
                mascara, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
            if not contornos:
                continue
            d = []
            for c in contornos:
                if cv2.contourArea(c) < area_min:
                    continue
                ap = cv2.approxPolyDP(c, eps, True)
                if len(ap) < 3:
                    continue
                d.append("M" + " L".join(
                    f"{x},{y}" for x, y in ap.reshape(-1, 2)) + " Z")
            if not d:
                continue
            b, g, r = (int(v) for v in centros[i])
            opacidad = max(0.05, float(alfa[etiquetas == i].mean()))
            partes.append(f'<path d="{" ".join(d)}" fill="rgb({r},{g},{b})" '
                          f'fill-opacity="{opacidad:.2f}" fill-rule="evenodd"/>')

        if not partes:
            raise ValueError("nada que trazar (imagen plana o sin contraste)")

        svg = ('<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
               f'<svg xmlns="http://www.w3.org/2000/svg" width="{ancho}" '
               f'height="{alto}" viewBox="0 0 {ancho} {alto}">\n'
               f'  <title>{self._titulo(ruta)}</title>\n'
               + "\n".join("  " + p for p in partes) + "\n</svg>\n")
        with open(salida, "w", encoding="utf-8") as f:
            f.write(svg)

    def _asegurar_dimensiones(self, origen, svg):
        try:
            with open(svg, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read()
            m = RE_SVG_TAG.search(txt)
            if not m:
                return
            cab = m.group(0)
            if "width=" in cab and "height=" in cab:
                return
            tam = QImageReader(origen).size()
            if not tam.isValid():
                return
            w, h = ((tam.height(), tam.width()) if self.rotacion in (90, 270)
                    else (tam.width(), tam.height()))
            nueva = cab
            if "viewBox=" not in nueva:
                nueva = nueva[:-1] + f' viewBox="0 0 {w} {h}"' + ">"
            if "width=" not in nueva:
                nueva = nueva[:-1] + f' width="{w}"' + ">"
            if "height=" not in nueva:
                nueva = nueva[:-1] + f' height="{h}"' + ">"
            with open(svg, "w", encoding="utf-8") as f:
                f.write(txt[:m.start()] + nueva + txt[m.end():])
        except Exception as e:
            self.aviso.emit(f"no se pudo normalizar {os.path.basename(svg)}: {e}")

    def run(self):
        hechas, total = [], len(self.rutas)
        for idx, ruta in enumerate(self.rutas):
            if self._cancelar:
                self.cancelado.emit()
                return
            try:
                salida = self._ruta_libre(self._ruta_salida(ruta))
                carpeta = os.path.dirname(salida)
                if carpeta:
                    os.makedirs(carpeta, exist_ok=True)

                if self.modo in ("trace", "trace_cv"):
                    if self.modo == "trace" and vtracer_disponible():
                        try:
                            self._vectorizar(ruta, salida)
                        except Exception as e:
                            if not cv_disponible():
                                raise
                            self.aviso.emit(f"vtracer falló en "
                                            f"{os.path.basename(ruta)}; respaldo OpenCV")
                            self._vectorizar_cv(ruta, salida)
                    else:
                        self._vectorizar_cv(ruta, salida)
                    self._asegurar_dimensiones(ruta, salida)
                else:
                    self._empaquetar(ruta, salida)
                hechas.append(salida)
            except Exception as e:
                self.error.emit(f"{os.path.basename(ruta)}: {e}")
                if not self.continuar_errores:
                    self.completado.emit(hechas)
                    return
            self.progreso.emit(idx + 1, total)
        self.completado.emit(hechas)


# ---------------------------------------------------------------- diálogo
class DialogoConvertirSVG(QDialog):
    """Diálogo modal de conversión. Emite `guardados` con las rutas escritas."""

    guardados = pyqtSignal(list)

    def __init__(self, padre=None, rutas=None, rotacion=0):
        super().__init__(padre)
        self.setWindowTitle("Convertir a SVG")
        self.setStyleSheet(QSS)
        self.setWindowModality(Qt.WindowModal)
        self.resize(940, 580)
        self.setAcceptDrops(True)

        self.archivos = []
        self.indice = 0
        self.rotacion = rotacion % 360
        self.worker = None
        self.progress_dialog = None
        self.ocupado = False
        self._marca_cola = True

        self._ui()
        self._actualizar_modo()
        self._actualizar_botones()
        if rutas:
            self._agregar_rutas(list(rutas))

    # -------------------------------------------------------- UI
    def _ui(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(10, 10, 10, 10)
        raiz.setSpacing(8)

        cab = QHBoxLayout()
        t = QLabel("CONVERSIÓN A SVG")
        t.setObjectName("Sec")
        cab.addWidget(t)
        cab.addStretch(1)
        self.lbl_rot = QLabel(f"rot {self.rotacion}°")
        cab.addWidget(self.lbl_rot)
        raiz.addLayout(cab)

        split = QSplitter(Qt.Horizontal)

        izq = QWidget()
        li = QVBoxLayout(izq)
        li.setContentsMargins(0, 0, 0, 0)

        self.tabla = QTableWidget(0, 2)
        self.tabla.setHorizontalHeaderLabels(["Archivo", "Estado"])
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla.setAlternatingRowColors(True)
        hh = self.tabla.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tabla.currentCellChanged.connect(self._ir_a_fila)
        li.addWidget(self.tabla, 1)

        fl = QHBoxLayout()
        for texto, cb_ in (("+", self._agregar_dialogo),
                           ("Carpeta", self._agregar_carpeta),
                           ("−", self._quitar_seleccion),
                           ("Vaciar", self._vaciar)):
            b = QPushButton(texto)
            b.setFixedWidth(72 if texto == "Carpeta" else 40)
            b.clicked.connect(cb_)
            fl.addWidget(b)
        fl.addStretch(1)
        li.addLayout(fl)

        opc = QFrame()
        lo = QVBoxLayout(opc)
        lo.setContentsMargins(0, 0, 0, 0)

        self.cmb_modo = QComboBox()
        self.cmb_modo.addItem("Empaquetar · sin pérdida", "embed")
        self.cmb_modo.addItem("Vectorizar · trazado real", "trace")
        self.cmb_modo.addItem("Vectorizar · OpenCV", "trace_cv")
        self.cmb_modo.currentIndexChanged.connect(self._actualizar_modo)
        lo.addWidget(self.cmb_modo)

        fp = QHBoxLayout()
        fp.addWidget(QLabel("Precisión"))
        self.sld_prec = QSlider(Qt.Horizontal)
        self.sld_prec.setRange(2, 8)
        self.sld_prec.setValue(6)
        self.lbl_prec = QLabel("6")
        self.lbl_prec.setFixedWidth(16)
        self.sld_prec.valueChanged.connect(lambda v: self.lbl_prec.setText(str(v)))
        fp.addWidget(self.sld_prec, 1)
        fp.addWidget(self.lbl_prec)
        lo.addLayout(fp)

        fm = QHBoxLayout()
        fm.addWidget(QLabel("Lado máx."))
        self.spn_max = QSpinBox()
        self.spn_max.setRange(0, 8192)
        self.spn_max.setSingleStep(128)
        self.spn_max.setValue(2048)
        self.spn_max.setSuffix(" px")
        self.spn_max.setSpecialValueText("sin límite")
        fm.addWidget(self.spn_max, 1)
        lo.addLayout(fm)

        self.chk_gzip = QCheckBox("Comprimir gzip (sólo embed)")
        lo.addWidget(self.chk_gzip)

        self.chk_misma = QCheckBox("Guardar junto al origen")
        self.chk_misma.setChecked(True)
        self.chk_misma.toggled.connect(self._actualizar_modo)
        lo.addWidget(self.chk_misma)

        fs = QHBoxLayout()
        self.edt_salida = QLineEdit()
        self.edt_salida.setPlaceholderText("carpeta destino")
        self.btn_salida = QPushButton("…")
        self.btn_salida.setFixedWidth(30)
        self.btn_salida.clicked.connect(self._elegir_salida)
        fs.addWidget(self.edt_salida, 1)
        fs.addWidget(self.btn_salida)
        lo.addLayout(fs)

        li.addWidget(opc)
        split.addWidget(izq)

        der = QWidget()
        ld = QVBoxLayout(der)
        ld.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        self.lbl_origen = QLabel("sin selección")
        self.lbl_origen.setObjectName("Origen")
        self.lbl_origen.setAlignment(Qt.AlignCenter)
        self.vista = VistaSVG()
        self.tabs.addTab(self.lbl_origen, "Origen")
        self.tabs.addTab(self.vista, "SVG")
        ld.addWidget(self.tabs, 1)

        z = QHBoxLayout()
        for texto, cb_ in (("Ajustar", self.vista.ajustar),
                           ("−", lambda: self.vista.zoom(1 / 1.25)),
                           ("+", lambda: self.vista.zoom(1.25)),
                           ("Girar", self._girar)):
            b = QPushButton(texto)
            b.setFixedWidth(70 if texto in ("Ajustar", "Girar") else 32)
            b.clicked.connect(cb_)
            z.addWidget(b)
        z.addStretch(1)
        ld.addLayout(z)

        split.addWidget(der)
        split.setSizes([420, 500])
        raiz.addWidget(split, 1)

        self.lbl_info = QLabel("Listo")
        self.lbl_info.setObjectName("Pie")
        raiz.addWidget(self.lbl_info)

        acciones = QHBoxLayout()
        self.b_guardar = QPushButton("Guardar como…")
        self.b_guardar.clicked.connect(self.guardar_esta)
        self.b_cola = QPushButton("Convertir cola")
        self.b_cola.setObjectName("Principal")
        self.b_cola.setMinimumHeight(32)
        self.b_cola.clicked.connect(self.convertir_cola)
        self.b_cancelar = QPushButton("Cancelar")
        self.b_cancelar.setEnabled(False)
        self.b_cancelar.clicked.connect(self._cancelar)
        b_cerrar = QPushButton("Cerrar")
        b_cerrar.clicked.connect(self.reject)

        acciones.addWidget(self.b_guardar)
        acciones.addWidget(self.b_cancelar)
        acciones.addStretch(1)
        acciones.addWidget(b_cerrar)
        acciones.addWidget(self.b_cola)
        raiz.addLayout(acciones)

    # -------------------------------------------------------- lista
    def dragEnterEvent(self, ev):
        if ev.mimeData().hasUrls():
            ev.acceptProposedAction()

    def dropEvent(self, ev):
        rutas = []
        for u in ev.mimeData().urls():
            if not u.isLocalFile():
                continue
            p = u.toLocalFile()
            if os.path.isdir(p):
                rutas += [os.path.join(p, n) for n in sorted(os.listdir(p))
                          if n.lower().endswith(EXT_RASTER)]
            else:
                rutas.append(p)
        self._agregar_rutas(rutas)
        ev.acceptProposedAction()

    def _agregar_dialogo(self):
        rutas, _ = QFileDialog.getOpenFileNames(self, "Agregar imágenes", "", FILTRO_ABRIR)
        if rutas:
            self._agregar_rutas(rutas)

    def _agregar_carpeta(self):
        d = QFileDialog.getExistingDirectory(self, "Agregar carpeta")
        if not d:
            return
        rutas = []
        for raiz, _, archivos in os.walk(d):
            rutas += [os.path.join(raiz, a) for a in sorted(archivos)
                      if os.path.splitext(a)[1].lower() in EXT_RASTER]
        if rutas:
            self._agregar_rutas(rutas)
        else:
            self.lbl_info.setText("La carpeta no contiene imágenes compatibles.")

    def _agregar_rutas(self, rutas):
        nuevas, primero = 0, len(self.archivos)
        for r in rutas:
            r = os.path.abspath(r)
            if r in self.archivos or not os.path.isfile(r):
                continue
            if os.path.splitext(r)[1].lower() not in EXT_RASTER:
                continue
            self.archivos.append(r)
            fila = self.tabla.rowCount()
            self.tabla.insertRow(fila)
            it = QTableWidgetItem(os.path.basename(r))
            it.setToolTip(r)
            self.tabla.setItem(fila, 0, it)
            self.tabla.setItem(fila, 1, QTableWidgetItem("en cola"))
            nuevas += 1
        if nuevas:
            self.cargar(0 if len(self.archivos) == nuevas else primero)
            self.lbl_info.setText(f"{nuevas} archivo(s) en cola")
        self._actualizar_botones()

    def _quitar_seleccion(self):
        for f in sorted({i.row() for i in self.tabla.selectedIndexes()}, reverse=True):
            self.tabla.removeRow(f)
            del self.archivos[f]
        if self.archivos:
            self.cargar(min(self.indice, len(self.archivos) - 1))
        else:
            self._limpiar()
        self._actualizar_botones()

    def _vaciar(self):
        self.archivos.clear()
        self.tabla.setRowCount(0)
        self.indice = 0
        self._limpiar()
        self.lbl_info.setText("Listo")

    def _limpiar(self):
        self.vista.limpiar()
        self.lbl_origen.setPixmap(QPixmap())
        self.lbl_origen.setText("sin selección")

    def _ir_a_fila(self, fila, *_):
        if 0 <= fila < len(self.archivos) and fila != self.indice:
            self.cargar(fila)

    def cargar(self, indice):
        if not self.archivos:
            return
        self.indice = indice % len(self.archivos)
        ruta = self.archivos[self.indice]

        lector = QImageReader(ruta)
        lector.setAutoTransform(True)
        tam = lector.size()
        if tam.isValid() and max(tam.width(), tam.height()) > 1600:
            lector.setScaledSize(tam.scaled(QSize(1600, 1600), Qt.KeepAspectRatio))
        pm = QPixmap.fromImage(lector.read())
        if pm.isNull():
            self.lbl_origen.setText("vista previa no disponible")
        else:
            self.lbl_origen.setPixmap(pm.scaled(self.lbl_origen.size(),
                                                Qt.KeepAspectRatio,
                                                Qt.SmoothTransformation))
        self.lbl_origen.setToolTip(ruta)
        self.tabs.setCurrentWidget(self.lbl_origen)
        self.tabla.setCurrentCell(self.indice, 0)
        self._actualizar_botones()

    # -------------------------------------------------------- opciones
    def _girar(self):
        if not self.archivos:
            return
        self.rotacion = (self.rotacion + 90) % 360
        self.lbl_rot.setText(f"rot {self.rotacion}°")
        self.vista.girar(self.rotacion)

    def _actualizar_modo(self):
        traza = self.cmb_modo.currentData() in ("trace", "trace_cv")
        self.sld_prec.setEnabled(traza)
        self.lbl_prec.setEnabled(traza)
        self.chk_gzip.setEnabled(not traza)
        self.edt_salida.setEnabled(not self.chk_misma.isChecked())
        self.btn_salida.setEnabled(not self.chk_misma.isChecked())
        if not vtracer_disponible():
            self.cmb_modo.setItemText(1, "Vectorizar · falta vtracer (usa OpenCV)")
        if not cv_disponible():
            self.cmb_modo.setItemText(2, "Vectorizar · falta opencv")

    def _actualizar_botones(self):
        hay, ocupado = bool(self.archivos), self.ocupado
        self.b_guardar.setEnabled(hay and not ocupado)
        self.b_cola.setEnabled(hay and not ocupado)
        self.b_cancelar.setEnabled(ocupado)

    def _elegir_salida(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta de destino",
                                             self.edt_salida.text())
        if d:
            self.edt_salida.setText(d)

    def _params(self):
        modo = self.cmb_modo.currentData()
        if modo == "trace" and not vtracer_disponible():
            QMessageBox.warning(self, "Falta dependencia",
                                "El modo vtracer necesita:\n\npip install vtracer")
            return None
        if modo == "trace_cv" and not cv_disponible():
            QMessageBox.warning(self, "Falta dependencia",
                                "El modo OpenCV necesita opencv-python.")
            return None
        carpeta = None
        if not self.chk_misma.isChecked():
            carpeta = self.edt_salida.text().strip()
            if not carpeta:
                QMessageBox.warning(self, "Carpeta requerida",
                                    "Elija una carpeta o active "
                                    "\"Guardar junto al origen\".")
                return None
        return dict(modo=modo, carpeta_salida=carpeta,
                    comprimir_gzip=self.chk_gzip.isChecked() and modo == "embed",
                    max_lado=self.spn_max.value(),
                    precision_color=self.sld_prec.value(),
                    rotacion=self.rotacion)

    # -------------------------------------------------------- ejecución
    def guardar_esta(self):
        if not self.archivos:
            return
        p = self._params()
        if p is None:
            return
        origen = self.archivos[self.indice]
        base = os.path.splitext(os.path.basename(origen))[0]
        sufijo = "_girada" if self.rotacion else ""
        destino, _ = QFileDialog.getSaveFileName(
            self, "Guardar SVG", f"{base}{sufijo}.svg", "SVG (*.svg)")
        if not destino:
            return
        if not destino.lower().endswith(".svg"):
            destino += ".svg"
        p.pop("carpeta_salida")
        self._lanzar([origen], salida_exacta=destino, **p)

    def convertir_cola(self):
        if not self.archivos:
            return
        p = self._params()
        if p is None:
            return
        self._lanzar(list(self.archivos), **p)

    def _lanzar(self, rutas, **kw):
        self.ocupado = True
        self._marca_cola = "salida_exacta" not in kw
        self._actualizar_botones()
        for f in range(self.tabla.rowCount()):
            self.tabla.item(f, 1).setText("en cola")

        self.progress_dialog = QProgressDialog(
            f"Convirtiendo 0 de {len(rutas)}…", "Cancelar", 0, len(rutas), self)
        for hijo in self.progress_dialog.children():
            if isinstance(hijo, QProgressBar):
                hijo.setTextVisible(False)
                break
        self.progress_dialog.setWindowTitle("Convirtiendo a SVG…")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setMinimumWidth(400)
        self.progress_dialog.setStyleSheet("""
            QProgressDialog { background: #14141c; border: 2px solid #a8822f; border-radius: 10px; }
            QProgressDialog QLabel { color: #f8ecc4; font-weight: bold; padding: 10px; }
            QProgressBar { border: 2px solid #a8822f; border-radius: 5px; background: #0a0a0f; }
            QProgressBar::chunk { background: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0,
                stop:0 #6b5320, stop:1 #e6c86e); border-radius: 3px; }
            QPushButton { background: #101018; color: #e6c86e; border: 2px solid #a8822f;
                border-radius: 7px; padding: 8px 20px; font-weight: bold; min-width: 80px; }
            QPushButton:hover { background: #a8822f; color: #0b0b0f; }
        """)
        self.progress_dialog.show()

        self.worker = ConvertirASVGWorker(rutas, **kw)
        self.worker.progreso.connect(self._on_progreso)
        self.worker.completado.connect(self._on_completado)
        self.worker.error.connect(self._on_error)
        self.worker.cancelado.connect(self._on_cancelado)
        self.worker.aviso.connect(self.lbl_info.setText)
        self.progress_dialog.canceled.connect(self.worker.cancelar)
        self.worker.start()

    def _cancelar(self):
        if self.worker:
            self.worker.cancelar()
            self.lbl_info.setText("Cancelación solicitada…")

    def _cerrar_dialogo(self):
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None

    def _on_progreso(self, actual, total):
        if self.progress_dialog:
            self.progress_dialog.setValue(actual)
            self.progress_dialog.setLabelText(f"Convirtiendo {actual} de {total}…")
        fila = actual - 1 if self._marca_cola else self.indice
        if 0 <= fila < self.tabla.rowCount():
            self.tabla.item(fila, 1).setText("listo")

    def _on_error(self, mensaje):
        nombre = mensaje.split(":", 1)[0]
        for f in range(self.tabla.rowCount()):
            if self.tabla.item(f, 0).text() == nombre:
                self.tabla.item(f, 1).setText("error")
        self.lbl_info.setText("ERROR · " + mensaje)

    def _on_cancelado(self):
        self._cerrar_dialogo()
        self.ocupado = False
        self.worker = None
        self.lbl_info.setText("Cancelado.")
        self._actualizar_botones()

    def _on_completado(self, rutas):
        self._cerrar_dialogo()
        self.ocupado = False
        self.worker = None
        self._actualizar_botones()
        if not rutas:
            self.lbl_info.setText("No se generó ningún archivo.")
            return
        self._mostrar_svg(rutas[-1])
        self.lbl_info.setText(f"Generado: {os.path.basename(rutas[-1])} "
                              f"({len(rutas)} archivo(s))")
        QMessageBox.information(self, "Generado Exitosamente.", f"Generado: {os.path.basename(rutas[-1])} - ({len(rutas)} archivo(s))")
        self.guardados.emit(list(rutas))

    def _mostrar_svg(self, ruta):
        try:
            with open(ruta, "rb") as f:
                datos = f.read()
            if datos[:2] == b"\x1f\x8b":
                datos = gzip.decompress(datos)
        except Exception:
            return
        render = QSvgRenderer(QByteArray(datos))
        if not render.isValid():
            return
        item = QGraphicsSvgItem()
        item.setSharedRenderer(render)
        if item.boundingRect().isEmpty():
            return
        self.vista.mostrar(item)
        self.vista.girar(0)
        self.tabs.setCurrentWidget(self.vista)

    def closeEvent(self, ev):
        if self.worker and self.worker.isRunning():
            self.worker.cancelar()
            self.worker.wait(3000)
        super().closeEvent(ev)


def abrir_convertidor(padre, rutas=None, rotacion=0):
    """Atajo: crea, conecta y ejecuta el diálogo."""
    dlg = DialogoConvertirSVG(padre, rutas=rutas, rotacion=rotacion)
    return dlg


# ---------------------------------------------------------------- prueba suelta
if __name__ == "__main__":
    from PyQt5.QtWidgets import QMainWindow

    class Prueba(QMainWindow):
        def __init__(self, ruta=None):
            super().__init__()
            self.setWindowTitle("prueba convertidor_svg")
            self.resize(700, 420)
            b = QPushButton("Abrir convertidor", self)
            b.move(20, 20)
            b.clicked.connect(self.abrir)
            self.ruta = ruta
            if ruta:
                QTimer.singleShot(100, self.abrir)

        def abrir(self):
            dlg = DialogoConvertirSVG(self, rutas=[self.ruta] if self.ruta else None)
            dlg.guardados.connect(lambda rs: print("generados:", rs))
            dlg.exec_()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = Prueba(sys.argv[1] if len(sys.argv) > 1 else None)
    w.show()
    sys.exit(app.exec_())