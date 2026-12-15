# Catálogo de WhatsApp: conexión, IDs y precios

Especia atiende los carritos que los clientes envían desde el catálogo del número de Saboryarte (`app/carrito.py`).
Para eso necesita tres cosas: que WhatsApp muestre el catálogo de Commerce Manager, saber qué producto es cada ID
del catálogo, y que el catálogo muestre los mismos precios que cobra Especia.

## Estado (15 de diciembre de 2026)

- Catálogo: **«Saboryarte - WhatsApp»** (ID 1432047235809772) en Commerce Manager, con los 12 productos
  *Eligible* y *In stock*, todos creados a mano («Manual entry»). Sus precios coinciden con `precios.yaml`.
- Vinculado al +57 323 8045194 en WhatsApp Manager → Catálogo, con «Show catalog icon in chat header» y
  «Show "Add to cart" button» encendidos.
- **Pendiente:** el catálogo todavía no aparece en los celulares de los clientes. Falta revisar en el celular de
  Saboryarte, en WhatsApp Business → **Herramientas** → **Catálogo**, que la app muestre los 12 productos.
- El otro catálogo, «WhatsApp Product Catalog» (ID 554598306962486), es el que se creó dentro de la app. Quedó
  archivado al vincular el nuevo, y Commerce Manager no lo deja abrir.

## 1. Que WhatsApp muestre el catálogo de Commerce Manager

En coexistencia, Meta no deja conectar el catálogo por la API («This operation can not be performed on SMB
business type»): se hace a mano. Al conectar uno nuevo, el catálogo anterior queda archivado y los clientes dejan
de verlo, así que antes revisa en Commerce Manager → Catálogo → **Products** que estén los 12 productos con foto,
nombre y descripción.

**Conectarlo**, en la app de WhatsApp Business del celular del número: **Herramientas** → **Catálogo** → **Más**
(⋮) → **Configuración del catálogo** → **Conectar catálogo**. O en WhatsApp Manager → **Account tools** →
**Catalog**. Ahí mismo deben quedar encendidos el ícono del catálogo y el botón del carrito.

**Si no se ve en los celulares**, en este orden:
1. En Commerce Manager → Products, que todos digan *Eligible* (no *In review* ni *Rejected*).
2. En el celular de Saboryarte, actualizar WhatsApp Business, cerrarla del todo y abrir Herramientas → Catálogo:
   deben aparecer los productos de Commerce Manager.
3. En el celular de prueba, cerrar WhatsApp del todo y abrir el perfil de Saboryarte (tocar el nombre del chat).
4. Esperar unas horas: el cambio puede tardar en llegar a los celulares (Meta no publica cuánto).
5. Si al día siguiente sigue sin verse: en WhatsApp Manager → Catalog, **Disconnect**, conectar el mismo catálogo
   otra vez y volver a encender los dos interruptores. Si tampoco, soporte de Meta desde WhatsApp Manager → Ayuda.

La API de Meta no muestra la configuración del catálogo de un número en coexistencia (`whatsapp_commerce_settings`
responde vacío aunque esté encendida), así que esto solo se confirma desde los celulares.

## 2. Los IDs de los productos

Cada producto del catálogo tiene un «Content ID» (Commerce Manager → Products, debajo del nombre). Están en
`contenido/catalogo_whatsapp.yaml`, a la derecha del producto que corresponde: `sal-de-oro`, `kit-x2`,
`mezcla-tierra-de-fuego`… Un ID nuevo sirve sin reiniciar el bot.

Si agregan un producto al catálogo, hay que poner su ID en ese archivo; mientras no esté, los carritos que lo traen
pasan a Juanita y el correo al equipo dice «El producto con ID … no está en contenido/catalogo_whatsapp.yaml».

## 3. Precios: se cambian a mano en el catálogo

Especia cobra siempre con `contenido/precios.yaml`. El catálogo muestra los precios que tiene cada producto en
Commerce Manager, así que **cuando cambie un precio en `precios.yaml`, hay que cambiarlo también en el catálogo**:

1. Commerce Manager → catálogo **Saboryarte - WhatsApp** → **Products**.
2. Toca el nombre del producto → en **Price** escribe el precio nuevo (en pesos, sin puntos: `48000`) → **Save**.
3. Revisa que la lista muestre el precio nuevo y que el producto siga en *Eligible*.

Conviene cambiarlo el mismo día en que el bot se reinicia con los precios nuevos.

**Si se olvida**, Especia no cobra un precio distinto al que vio el cliente: pasa ese carrito a Juanita, y el correo
al equipo dice qué producto no cuadra («el catálogo muestra $47.000 COP y Especia cobra $48.000»).

### Por qué no se actualiza solo

Revisado en Commerce Manager el 15 de diciembre de 2026, sin crear nada:

- **Supplementary data**, la opción que solo actualiza productos que ya existen, está desactivada: «There are no
  existing data feeds to supplement». Solo funciona sobre un archivo de datos principal, y los productos se
  crearon a mano.
- **Data file** (archivo programado desde una dirección web) exige `title` e `image_link` en cada producto: sirve
  para crear el catálogo completo, no para cambiar solo precios.

Para que los precios se actualicen solos habría que pasar el catálogo entero a un archivo que publique Especia
(nombre, descripción, foto, enlace y precio de cada producto) y volver a crear los 12 productos desde ese archivo.
Por ahora no vale la pena: son pocos productos y los precios cambian poco.

Especia sigue publicando sus precios en `https://especia.mariomora.tech/catalogo/precios.csv` (ID y precio de
cada producto). Sirve para comparar a ojo con el catálogo, y sería la base de ese archivo completo.
