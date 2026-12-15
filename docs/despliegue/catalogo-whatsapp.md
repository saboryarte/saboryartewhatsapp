# Catálogo de WhatsApp: conexión, IDs y precios

Especia atiende los carritos que los clientes envían desde el catálogo del número de Saboryarte (`app/carrito.py`).
Para eso necesita tres cosas: que WhatsApp muestre el catálogo de Commerce Manager, saber qué producto es cada ID
del catálogo, y que el catálogo muestre los mismos precios que cobra Especia.

## Estado (15 de diciembre de 2026)

- Catálogo: **«Saboryarte - WhatsApp»** (ID 1432047235809772) en Commerce Manager, con los 12 productos
  *Eligible* y *In stock*. Se crearon por la API (su origen dice «ads MCP server»), no con un archivo de datos.
  Sus precios coinciden con `precios.yaml`.
- Vinculado al +57 323 8045194 en WhatsApp Manager → Catálogo, con «Show catalog icon in chat header» y
  «Show "Add to cart" button» encendidos.
- Los 12 productos tienen la categoría «Food & Beverages > Food > Spices & Seasonings». Ponérsela fue lo que
  hizo que aparecieran en WhatsApp (ver «Si la app dice que el catálogo no tiene productos»).
- **Pendiente:** confirmar en el celular de Saboryarte, en WhatsApp Business → **Herramientas** → **Catálogo**,
  que estén los 12 (el 15 de diciembre ya se veía el Kit × 2), y probar un carrito desde un celular de cliente.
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

### Si la app dice que el catálogo no tiene productos

Pasó el 15 de diciembre de 2026: la app decía «Saboryarte - WhatsApp está conectado», pero en **Administrador de
catálogos** salía «El catálogo no contiene productos», aunque Commerce Manager tenía los 12 *Eligible*. Llevaba
más de un día así, así que no era cuestión de esperar: los productos nunca le habían llegado a WhatsApp.

**Lo que lo arregló:** editar y guardar cada producto en Commerce Manager. Al guardar, Meta se lo vuelve a enviar a
WhatsApp. El Kit × 2 apareció en la app una o dos horas después; luego se hizo lo mismo con los otros 11.

1. Commerce Manager → **Products** → toca el producto → **Edit product**.
2. Si sale «Edits will be overwritten», elige **Edit in Commerce Manager** (el «ads MCP server» que creó los
   productos no los vuelve a actualizar, así que no se pierde nada).
3. Cambia algo que el cliente no note. Se usó **Facebook product category** → Food & Beverages → Food →
   **Spices & Seasonings**, que además estaba vacía. Ya está puesta en los 12; si vuelve a pasar, sirve corregir
   una tilde de la descripción o volver a escribir el mismo precio.
4. **Save changes**, y revisar la app en una o dos horas.

Lo que no sirvió: esperar, y encender el catálogo y el carrito por la API (responde `success` pero no cambia
nada en coexistencia). El campo «Quantity to sell» no se puede editar desde el editor de un producto.

### Otras revisiones si no se ve en los celulares

1. En Commerce Manager → Products, que todos digan *Eligible* (no *In review* ni *Rejected*). El único problema
   que marca hoy, «Products without video», no impide que se vean.
2. En el celular de Saboryarte, actualizar WhatsApp Business, cerrarla del todo y abrir Herramientas → Catálogo:
   deben aparecer los productos de Commerce Manager. Si dice que no tiene productos, ver la sección anterior.
3. En el celular de prueba, cerrar WhatsApp del todo y abrir el perfil de Saboryarte (tocar el nombre del chat).
4. Si sigue sin verse: en la app, Herramientas → Catálogo → Configuración del catálogo → **Desconectar**,
   conectar el mismo catálogo otra vez y revisar que el carrito siga encendido. Si tampoco, soporte de Meta desde
   WhatsApp Manager → Ayuda.

Una prueba rápida: escribirle «catálogo» a Especia desde un celular de cliente. Responde con el botón «Ver
catálogo»; si en vez de eso muestra «Kits / Hacer mi pedido», Meta rechazó el mensaje del catálogo.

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
3. Revisa que la lista muestre el precio nuevo y que el producto siga en *Eligible*. Al guardar, Meta le envía el
   producto a WhatsApp; el precio nuevo puede tardar una o dos horas en verse en la app.

Conviene cambiarlo el mismo día en que el bot se reinicia con los precios nuevos.

**Si se olvida**, Especia no cobra un precio distinto al que vio el cliente: pasa ese carrito a Juanita, y el correo
al equipo dice qué producto no cuadra («el catálogo muestra $47.000 COP y Especia cobra $48.000»).

### Por qué no se actualiza solo

Revisado en Commerce Manager el 15 de diciembre de 2026, sin crear nada:

- **Supplementary data**, la opción que solo actualiza productos que ya existen, está desactivada: «There are no
  existing data feeds to supplement». Solo funciona sobre un archivo de datos principal, y los productos no se
  crearon con uno.
- **Data file** (archivo programado desde una dirección web) exige `title` e `image_link` en cada producto: sirve
  para crear el catálogo completo, no para cambiar solo precios.

Para que los precios se actualicen solos habría que pasar el catálogo entero a un archivo que publique Especia
(nombre, descripción, foto, enlace y precio de cada producto) y volver a crear los 12 productos desde ese archivo.
Por ahora no vale la pena: son pocos productos y los precios cambian poco.

Especia sigue publicando sus precios en `https://especia.mariomora.tech/catalogo/precios.csv` (ID y precio de
cada producto). Sirve para comparar a ojo con el catálogo, y sería la base de ese archivo completo.
