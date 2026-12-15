"""Carritos del catálogo de WhatsApp: el cliente arma el pedido en el catálogo y lo envía como mensaje «order».

Cada producto del catálogo se reconoce por su ID (contenido/catalogo_whatsapp.yaml). Los precios siempre salen de
contenido/precios.yaml: si el carrito trae un producto sin relacionar o muestra otro precio, Especia no cobra y lo
atiende una persona. Los kits llegan sin mezclas (el cliente las elige después, por el chat).
"""
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .flows import format_price, get_product, kit_price, ordered_mix_ids

logger = logging.getLogger(__name__)

_RUTA = Path(__file__).resolve().parent.parent / "contenido" / "catalogo_whatsapp.yaml"


@dataclass
class Carrito:
    # Ítems del pedido ya completos (mezclas, kit mini y kits de 6, que traen todas las mezclas).
    listos: list[dict] = field(default_factory=list)
    # Tamaño de cada kit al que le faltan las mezclas: uno por unidad («2 × Kit x2» son dos kits por armar).
    kits: list[int] = field(default_factory=list)
    # Lo que debe revisar una persona antes de cobrar.
    problemas: list[str] = field(default_factory=list)
    # Lo que pidió, en una línea por producto, para el archivo de chats y la ficha del equipo.
    lineas: list[str] = field(default_factory=list)


def catalog_ids() -> dict[str, str]:
    """ID del catálogo → producto de Especia («sal_de_oro», «kit_mini», «kit_2»…). Se lee en cada carrito: un ID
    nuevo sirve sin reiniciar el bot."""
    try:
        raw = yaml.safe_load(_RUTA.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError):
        logger.exception("No se pudo leer %s: todos los carritos pasan a una persona", _RUTA.name)
        return {}
    return {str(value).strip(): key for key, value in raw.items() if value not in (None, "") and str(value).strip()}


def _kit_size(product_id: str) -> int | None:
    if product_id.startswith("kit_") and product_id[4:].isdigit():
        return int(product_id[4:])
    return None


def _name(product_id: str) -> str:
    size = _kit_size(product_id)
    return f"Kit de {size} mezclas" if size else get_product(product_id)["nombre"]


def _expected_price(product_id: str) -> int | None:
    size = _kit_size(product_id)
    if size:
        return kit_price(size)
    product = get_product(product_id)
    return product["precio"] if product else None


def _price(value: Any) -> int | None:
    try:
        return round(float(value))
    except (TypeError, ValueError):
        return None


def read_cart(order: dict[str, Any]) -> Carrito:
    ids = catalog_ids()
    cart = Carrito()
    for item in order.get("product_items") or []:
        retailer_id = str(item.get("product_retailer_id", "")).strip()
        try:
            quantity = int(item.get("quantity"))
        except (TypeError, ValueError):
            quantity = 0
        price, currency = _price(item.get("item_price")), item.get("currency") or ""
        shown_price = f"{format_price(price)} {currency}".strip() if price is not None else "sin precio"
        product_id = ids.get(retailer_id)
        if product_id is None or _expected_price(product_id) is None:
            cart.lineas.append(f"{quantity} × producto del catálogo con ID {retailer_id} ({shown_price})")
            cart.problemas.append(
                f"El producto con ID {retailer_id} no está en contenido/catalogo_whatsapp.yaml: hay que agregarlo."
            )
            continue
        name, expected = _name(product_id), _expected_price(product_id)
        cart.lineas.append(f"{quantity} × {name} ({shown_price})")
        if not 1 <= quantity <= 100:
            cart.problemas.append(f"{name}: cantidad fuera de lo normal ({quantity}).")
        if currency != "COP" or price != expected:
            cart.problemas.append(f"{name}: el catálogo muestra {shown_price} y Especia cobra {format_price(expected)}.")
        size = _kit_size(product_id)
        if size and size >= len(ordered_mix_ids()):
            cart.listos.append({"kit": ordered_mix_ids(), "cantidad": quantity})
        elif size:
            cart.kits.extend([size] * quantity)
        else:
            cart.listos.append({"producto": product_id, "cantidad": quantity})
    if not cart.lineas:
        cart.problemas.append("El carrito llegó vacío.")
    return cart


def price_feed() -> str:
    """Archivo de precios para el catálogo de WhatsApp: una fila por producto con ID, con el precio de precios.yaml.

    Se publica en /catalogo/precios.csv para comparar con el catálogo. Commerce Manager no lo puede leer solo: el
    catálogo se creó a mano y Meta solo acepta un archivo de precios encima de un archivo de datos completo
    (docs/despliegue/catalogo-whatsapp.md). Solo trae «id» y «price».
    """
    lines = ["id,price"]
    for retailer_id, product_id in sorted(catalog_ids().items(), key=lambda pair: pair[1]):
        price = _expected_price(product_id)
        if price is None:
            logger.warning("El ID %s del catálogo apunta a «%s», que no tiene precio: no va en el archivo",
                           retailer_id, product_id)
            continue
        safe_id = retailer_id.replace('"', '""')
        lines.append(f'"{safe_id}",{price}.00 COP')
    return "\n".join(lines) + "\n"


def cart_text(order: dict[str, Any]) -> str:
    """Lo que envió el cliente, para el archivo de chats."""
    note = (order.get("text") or "").strip()
    lines = ", ".join(read_cart(order).lineas) or "vacío"
    return f"[Carrito] {lines}" + (f" · Nota: {note}" if note else "")


def merge_kits(items: list[dict]) -> list[dict]:
    """Junta los kits con las mismas mezclas («2 × Kit de 2 mezclas (Sal de oro, Sal de sol)»)."""
    merged: list[dict] = []
    for item in items:
        twin = next((m for m in merged if "kit" in item and "kit" in m and set(m["kit"]) == set(item["kit"])), None)
        if twin:
            twin["cantidad"] = twin.get("cantidad", 1) + item.get("cantidad", 1)
        else:
            merged.append(dict(item))
    return merged
