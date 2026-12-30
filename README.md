# 🚀 Mi Proyecto Libre

━━━━━━━━━━━━━━━━━━━━━━━━━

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

Versión del Soft: v1.4 (V.T.R)
Nombre del Soft: V.T.R v1.4
Visor Universal de Imágenes Multi-Formato

━━━━━━━━━━━━━━━━━━━━━━━━━

## Uso

```
python main.py
```

## Licencia

MIT