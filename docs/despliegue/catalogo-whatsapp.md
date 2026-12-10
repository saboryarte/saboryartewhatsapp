# Catálogo de WhatsApp: IDs y precios automáticos

Especia atiende los carritos que los clientes envían desde el catálogo del número de Saboryarte (`app/carrito.py`).
Para eso necesita dos cosas: saber qué producto es cada ID del catálogo, y que el catálogo muestre los mismos
precios que cobra Especia.

## 0. Que WhatsApp muestre el catálogo de Commerce Manager

Revisado el 10 de diciembre de 2026: el número de Saboryarte (+57 323 8045194) **no tiene conectado ningún
catálogo de Commerce Manager** (Meta responde `whatsapp_commerce_settings` vacío). Lo que ven los clientes es el
catálogo creado dentro de la app de WhatsApp Business. Ese catálogo no recibe archivos de precios, y sus IDs no son
los de Commerce Manager.

En coexistencia, Meta no deja conectar el catálogo por la API («This operation can not be performed on SMB
business type»): se hace a mano, desde el celular que tiene la app.

**Antes de cambiarlo**, revisa en Commerce Manager → Catálogo → Artículos que estén los 12 productos (6 mezclas,
kit mini y kits de 2, 3, 4, 5 y 6), con foto, nombre y descripción. Al conectar, el catálogo de la app queda
archivado y los clientes dejan de verlo: si a Commerce Manager le falta un producto, desaparece de WhatsApp.

**Cambiarlo** (en la app de WhatsApp Business, en el celular del número): **Herramientas** → **Catálogo** →
**Más** (⋮) → **Configuración del catálogo** → **Conectar catálogo**, elige el de Commerce Manager y confirma. Los
nombres del menú pueden variar un poco según la versión de la app. Si la app no muestra esa opción, se hace en
WhatsApp Manager → **Herramientas de la cuenta** → **Catálogo** → **Elegir un catálogo**.

**Después de cambiarlo:**
1. Desde otro WhatsApp, abre el catálogo de Saboryarte y revisa que se vean los productos de Commerce Manager.
2. Envía un carrito de prueba con un producto (ver «Para repetir la prueba» abajo).
3. Copia los IDs de Commerce Manager en `contenido/catalogo_whatsapp.yaml` (paso 1). Los IDs que llegaban del
   catálogo de la app ya no sirven.

**Para repetir la prueba** desde un WhatsApp que no sea el de Saboryarte: arma un carrito y envíalo. Con esta
versión desplegada, si el producto todavía no tiene ID en `catalogo_whatsapp.yaml`, Especia pasa el chat a Juanita
y el correo al equipo dice «El producto con ID … no está en contenido/catalogo_whatsapp.yaml»: así se ve qué ID
trae cada producto. En el registro del servidor queda «Carrito del catálogo recibido».

## 1. Los IDs de los productos

En Commerce Manager → **Catálogo** → **Artículos**, cada producto tiene un «ID de contenido». Cópialo en
`contenido/catalogo_whatsapp.yaml`, a la derecha del producto que corresponde (el archivo explica cómo). Un ID
nuevo sirve sin reiniciar el bot.

Mientras un producto no tenga su ID, los carritos que lo traen pasan a Juanita.

## 2. Precios automáticos

Especia publica sus precios en:

```
https://especia.mariomora.tech/catalogo/precios.csv
```

El archivo tiene una fila por cada producto que ya tiene ID, con el precio de `contenido/precios.yaml`:

```
id,price
"28374651",48000.00 COP
```

Solo trae el ID y el precio: no crea productos, no los borra y no cambia fotos, nombres ni disponibilidad. Si
cambia un precio en `precios.yaml`, el archivo cambia cuando el bot se reinicia con esa versión, y el catálogo lo
toma en la siguiente lectura programada.

### Conectarlo en Commerce Manager (una sola vez)

Antes, abre el enlace del archivo en el navegador y revisa que aparezcan todos los productos con sus IDs.

Commerce Manager → **Catálogo** → **Orígenes de datos** (Data sources). Ahí puede pasar una de dos cosas:

**A. El catálogo ya tiene un feed de datos** (aparece en «Feeds de datos»):
1. Ve a **Feeds complementarios** (Supplementary feeds) → **Agregar feed complementario**.
2. En «Selecciona los feeds de datos que quieres vincular», elige el feed del catálogo.
3. Elige **Usar una URL** y pega el enlace de arriba.
4. Moneda predeterminada: **COP**. Programación: **cada día** (o cada hora).

**B. Los productos se crearon a mano** (no hay ningún feed de datos):
1. **Agregar artículos** → **Feed de datos** → **Feed programado** y pega el enlace de arriba.
2. Moneda: **COP**. Programación: **cada día**.
3. Si Commerce Manager pregunta qué hacer con los artículos que no están en el archivo, elige la opción que los
   **conserva** o que **solo actualiza** (nunca «reemplazar» ni «eliminar»).

Meta no documenta con claridad si la opción B actualiza productos creados a mano. Por eso, la primera vez:

1. En el catálogo, cambia a mano el precio de un producto con ID (por ejemplo, el Kit x2 a $1.000).
2. En el feed recién creado, toca **Subir ahora** (Request update).
3. Espera a que termine y revisa en **Artículos** que el precio volvió a $48.000, y que no aparezcan productos
   repetidos ni con errores.

Si el precio no vuelve o aparecen productos repetidos, borra ese feed: los precios se siguen cambiando a mano, y
Especia sigue protegiendo el cobro (si un precio del carrito no coincide, no cobra y le pasa el chat a Juanita).

Meta no lee el archivo más de una vez por hora.
