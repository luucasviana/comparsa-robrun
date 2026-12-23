# Comparsa

Traductor de voz para ROB RUN. Comparsa escucha lo que dicen los otros jugadores, lo traduce y muestra el texto en una ventana. También sugiere respuestas cortas, con la pronunciación, para que las digas con tu propia voz.

Hecho por @luucasviana. Apoyo: Yowpi Tech.

<!-- só no TXT
Para enterarte de las novedades, sigue a @luucasviana en X: x.com/luucasviana
fim -->
<!-- só no GitHub -->
Para enterarte de las novedades, [sigue a @luucasviana en X](https://x.com/intent/follow?screen_name=luucasviana).

[Português](README.md) · [English](README.en.md) · **Español**

![Comparsa traduciendo una frase y sugiriendo respuestas](codigo-aberto/instalador/imagens/painel-es.png)
<!-- fim -->

## Lo que necesitas

- Windows 11 de 64 bits. En Windows 10 debería funcionar, pero todavía no lo probamos.
- Internet y 1 GB libre en el disco.
- Una clave gratis de Google, que consigues en el paso 2.

## 1. Instala

<!-- só no GitHub -->
1. Haz clic en [**Comparsa.zip**](https://github.com/luucasviana/comparsa-robrun/releases/latest/download/Comparsa.zip) para descargarlo. Si el navegador avisa que el archivo no se descarga con frecuencia, elige conservarlo.
   <!-- fim -->
1. Cierra el juego.
1. Haz clic con el botón derecho en **Comparsa.zip** y elige **Extraer todo**.
1. En la carpeta que se abre, haz doble clic en **Comparsa-Setup.exe**.
1. Si aparece la pantalla "Windows protegió su PC", haz clic en **Más información** y después en **Ejecutar de todas formas**. El aviso aparece porque el programa es nuevo y no tiene una firma digital de pago.
1. Elige el idioma, lee y acepta los términos, marca los accesos directos que quieras y haz clic en **Instalar**.
1. Al final, haz clic en **Finalizar**. Comparsa se abre solo.

La primera vez, descarga la parte que reconoce la voz (464 MB). Deja la ventana abierta hasta que termine. Mientras descarga, sigue con el paso 2.

## 2. Consigue tu clave gratis de Google

La clave activa la inteligencia artificial que traduce. La primera pantalla de Comparsa ya te la pide.
<!-- só no GitHub -->
![La pantalla que pide la clave, con los tres pasos](codigo-aberto/instalador/imagens/chave-es.png)

<!-- fim -->

1. Abre aistudio.google.com/apikey. El botón **Abrir**, en la primera pantalla, te lleva hasta ahí.
1. Entra con tu cuenta de Google y acepta los términos.
1. Copia la clave, que ya aparece lista. Si no aparece ninguna, haz clic en **Create API key** (crear clave de API).
1. Pega la clave en Comparsa y haz clic en **Conectar**. Una clave nueva puede tardar hasta un minuto en funcionar.

Antes de usarla, ten en cuenta que:

- Google exige 18 años. En el plan gratis, puede leer las frases para mejorar sus productos.
- La clave es solo tuya. No se la mandes a nadie y no la muestres en un directo.
- También sirve una clave de Claude o de GPT. Pégala igual y Comparsa la reconoce. Esos dos son de pago.
- Sin clave, puedes usar las frases listas y leer lo que dicen en inglés, sin traducción.

## 3. Elige tu tono

En la segunda pantalla, elige uno de los tres tonos y haz clic en **Continuar**. El tono es tu personaje: la forma en que las respuestas sugeridas hablan por ti. Vienen tres listos: Paz y amistad, Bromista y Directo. El paso 6 muestra cómo crear el tuyo.

## 4. Prueba el sonido

En la tercera pantalla, haz clic en **Reproducir prueba**. Las barras se mueven y aparece la traducción. Si las barras no se mueven, el sonido sale por otro dispositivo: elige los audífonos correctos en el sonido de Windows.

Después, haz clic en **Listo, a jugar**. El traductor ya queda encendido.

## 5. Úsalo en el juego

- Lo que dicen los demás aparece traducido, en letra grande. Al lado o abajo están las sugerencias: haz clic en una y léela en voz alta, tal como está escrita.
- ¿Quieres decir otra cosa? Escríbela en español, haz clic en **Traducir** y léela.
- Las próximas veces, abre Comparsa y haz clic en **Encender traductor**. Ctrl + Alt + X también lo enciende y lo apaga, incluso con el juego en primer plano.
- Con dos monitores, la ventana se abre en el segundo. Con uno solo, usa Alt + Tab para ir del juego a Comparsa.
- En el engranaje (**Ajustes**) puedes cambiar tu idioma y el idioma de ellos.
- Para salir, cierra la ventana con la X. El programa se cierra por completo.

## 6. Crea tu personaje

1. Haz clic en el engranaje (**Ajustes**), arriba en la ventana. En la línea **Tonos**, haz clic en **Editar**.
1. Haz clic en **Crear tono**.
1. Ponle un nombre y cuenta cómo hablas con ese tono.
1. Haz clic en **Guardar**.

<!-- só no GitHub -->
![La pantalla de tonos, con el nombre y la forma de hablar completos](codigo-aberto/instalador/imagens/tom-es.png)

<!-- fim -->
Cuanto más concreto, mejores las respuestas. Un ejemplo:

> Juego solo y soy tranquilo. Hablo poco, con educación, y dejo claro que no quiero pelear. Si alguien pide ayuda, lo ayudo.

Guardar solo almacena el tono. Para usarlo, vuelve a la pantalla principal, haz clic en el nombre del tono, encima de las sugerencias, y elige el nuevo. Así también cambias de tono en medio del juego.

## Si algo sale mal

- **No llega ningún sonido de la PC.** El juego suena en otro dispositivo. Haz clic en **Abrir el sonido de Windows** y elige los audífonos que usas.
- **Se acabó el límite gratis de hoy.** Google lo libera de nuevo al día siguiente. La pantalla muestra la hora, y la traducción vuelve sola.
- **No pude preparar la parte que escucha.** Revisa tu internet y el espacio en el disco. Después, haz clic en **Intentar de nuevo**.
- **El Control inteligente de aplicaciones bloqueó el instalador.** Esa protección de Windows 11 no abre programas sin firma digital, y en esa PC todavía no se puede instalar. No desactives la protección solo por Comparsa.
<!-- só no GitHub -->
- **Otro problema.** Presiona Windows + R, pega `%USERPROFILE%\.tradutor-voz` y presiona Enter. Abre un aviso en [Issues](https://github.com/luucasviana/comparsa-robrun/issues) y adjunta el archivo `registro.txt`. Solo guarda errores, nunca lo que se dijo, pero puede mostrar tu nombre de usuario de Windows.
<!-- fim -->
<!-- só no TXT
- Otro problema: presiona Windows + R, pega %USERPROFILE%\.tradutor-voz y presiona Enter. Mándale el archivo registro.txt a quien te pasó el programa. Solo guarda errores, nunca lo que se dijo.
fim -->

## Lo que Comparsa hace y lo que no hace

- Del juego, solo escucha el sonido que sale en tu PC. No usa el micrófono y no toca nada del juego.
- La voz se convierte en texto en tu propia PC. El sonido no se graba ni se envía.
- Al servicio de tu clave solo va texto: lo que dicen, lo que escribes, las respuestas que eliges y tu tono. Mientras está encendido, oye todo lo que suena en la PC: lo que se dice en otro idioma en una llamada de Discord o en un video también va.
- Tu clave queda cifrada en tu PC.
- Al abrirse, mira en GitHub si salió una versión nueva. Si salió, aparece el botón **Actualizar** arriba en la ventana. Solo cuando haces clic y confirmas, descarga la versión nueva, se cierra, la instala y se abre de nuevo. Tu clave y tus preferencias se mantienen.

## ¿Y Kefir?

Comparsa es un proyecto de un fan, sin relación con Kefir, la empresa de ROB RUN. Al construir la primera versión, le enviamos un correo a Kefir para explicarle que el programa no modifica el juego y que solo ayuda con el idioma. Ya fue informada y todavía no respondió. Esperamos su respuesta como una formalización, para que la comunidad lo use con su apoyo.

## Desinstalar

Abre la **Configuración** de Windows, entra en **Aplicaciones** y después en **Aplicaciones instaladas**. Busca Comparsa, haz clic en los tres puntos, después en **Desinstalar**, y confirma. Te pregunta si también quieres borrar la clave, las preferencias y la parte que reconoce la voz.

<!-- só no GitHub -->
## Para quien programa

El código está en la carpeta [codigo-aberto](codigo-aberto). La carpeta [instalador](instalador) guarda el mismo Comparsa.zip del paso 1.

- **Ejecutar desde el código:** instala Python 3.12 y abre `codigo-aberto\iniciar.bat`. Crea un entorno de Python en `%USERPROFILE%\.tradutor-voz\venv`.
- **Probar:** en la carpeta `codigo-aberto`, con el Python de ese entorno, ejecuta `python -m unittest`.
- **Generar el instalador:** en la misma carpeta y con el mismo Python, ejecuta `python instalador/montar.py CARPETA_DE_TRABAJO CARPETA_DE_SALIDA`. Necesita Inno Setup 7.

Código con licencia [MIT](LICENSE). Mira también las [licencias de bibliotecas y fuentes](codigo-aberto/LICENCAS.md) y los [términos de uso](codigo-aberto/instalador/termos/es.md).
<!-- fim -->
<!-- só no TXT
El código es abierto, con licencia MIT: github.com/luucasviana/comparsa-robrun
fim -->
