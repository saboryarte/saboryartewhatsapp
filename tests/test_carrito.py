"""Carritos del catálogo de WhatsApp (mensaje «order»): se vuelven un pedido cobrado con los precios de Especia."""
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app import carrito
from app.config import settings
from app.flows import get_step
from app.main import app
from app.state import load_conversation, save_conversation

REMITENTE = "573009998877"
IDS = """
sal_de_oro: "101"
sal_de_sol: "102"
sal_chilemon: "105"
kit_mini: "200"
kit_2: "302"
kit_3: "303"
kit_6: "306"
"""


@pytest.fixture(autouse=True)
def aislado(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "state_db_path", str(tmp_path / "conversaciones.db"))
    ruta = tmp_path / "catalogo_whatsapp.yaml"
    ruta.write_text(IDS, encoding="utf-8")
    monkeypatch.setattr(carrito, "_RUTA", ruta)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mocks(monkeypatch):
    m = {name: AsyncMock(return_value=True) for name in ("text", "list", "buttons", "notify")}
    m["ask"], m["order"], m["shipping"] = AsyncMock(return_value="respuesta"), AsyncMock(), AsyncMock()
    for name, attr in [("ask", "ask_claude"), ("text", "send_text"), ("list", "send_list"), ("buttons", "send_buttons"),
                       ("order", "extract_order"), ("shipping", "extract_shipping"), ("notify", "notify_team")]:
        monkeypatch.setattr(f"app.router.{attr}", m[name])
    return m


_contador = iter(range(10_000))


def _enviar(client, message: dict) -> None:
    client.post("/webhook", json={
        "object": "whatsapp_business_account",
        "entry": [{"id": "e1", "changes": [{"field": "messages", "value": {
            "messaging_product": "whatsapp",
            "metadata": {"phone_number_id": "p1"},
            "contacts": [{"profile": {"name": "Laura"}, "wa_id": REMITENTE}],
            "messages": [{"from": REMITENTE, "timestamp": "1", "id": f"wamid.c{next(_contador)}", **message}],
        }}]}],
    })


def carrito_(client, *productos, nota: str | None = None) -> None:
    """productos: (id del catálogo, cantidad, precio)."""
    order = {"catalog_id": "cat1", "product_items": [
        {"product_retailer_id": rid, "quantity": n, "item_price": precio, "currency": "COP"} for rid, n, precio in productos
    ]}
    if nota:
        order["text"] = nota
    _enviar(client, {"type": "order", "order": order})


def escribir(client, body: str) -> None:
    _enviar(client, {"type": "text", "text": {"body": body}})


def ultimo_texto(mocks) -> str:
    return mocks["text"].call_args.args[1]


def con_envio_guardado() -> None:
    conv = load_conversation(REMITENTE)
    conv.datos["envio"] = {"nombre": "Laura Gómez", "direccion": "Cra 43 # 10-20", "ciudad": "Envigado",
                           "telefono": "3001112233"}
    save_conversation(conv)


# ── Lectura del carrito ───────────────────────────────────────────────────────

class TestLectura:
    def test_mezclas_y_kit_mini_quedan_listos(self):
        cart = carrito.read_cart({"product_items": [
            {"product_retailer_id": "101", "quantity": 2, "item_price": 26000, "currency": "COP"},
            {"product_retailer_id": "200", "quantity": 1, "item_price": "60000.00", "currency": "COP"},
        ]})
        assert cart.problemas == []
        assert cart.listos == [{"producto": "sal_de_oro", "cantidad": 2}, {"producto": "kit_mini", "cantidad": 1}]
        assert cart.lineas == ["2 × Sal de oro ($26.000 COP)", "1 × Kit mini ($60.000 COP)"]

    def test_cada_kit_por_armar_cuenta_aparte_y_el_de_6_trae_todas(self):
        cart = carrito.read_cart({"product_items": [
            {"product_retailer_id": "302", "quantity": 2, "item_price": 48000, "currency": "COP"},
            {"product_retailer_id": "306", "quantity": 1, "item_price": 133000, "currency": "COP"},
        ]})
        assert cart.kits == [2, 2]
        assert cart.listos == [{"kit": ["sal_de_oro", "sal_de_sol", "sal_de_luna_rosa", "sal_de_la_vid",
                                        "sal_chilemon", "tierra_de_fuego"], "cantidad": 1}]

    def test_precio_distinto_al_de_especia_es_un_problema(self):
        cart = carrito.read_cart({"product_items": [
            {"product_retailer_id": "302", "quantity": 1, "item_price": 47000, "currency": "COP"},
        ]})
        assert cart.problemas == ["Kit de 2 mezclas: el catálogo muestra $47.000 COP y Especia cobra $48.000."]

    def test_producto_sin_id_es_un_problema(self):
        cart = carrito.read_cart({"product_items": [
            {"product_retailer_id": "999", "quantity": 1, "item_price": 26000, "currency": "COP"},
        ]})
        assert "999" in cart.problemas[0] and "catalogo_whatsapp.yaml" in cart.problemas[0]

    def test_sin_ids_todos_los_productos_son_problema(self, tmp_path, monkeypatch):
        monkeypatch.setattr(carrito, "_RUTA", tmp_path / "no_existe.yaml")
        assert carrito.read_cart({"product_items": [
            {"product_retailer_id": "101", "quantity": 1, "item_price": 26000, "currency": "COP"},
        ]}).problemas

    def test_carrito_vacio_es_un_problema(self):
        assert carrito.read_cart({"product_items": []}).problemas == ["El carrito llegó vacío."]

    def test_texto_para_el_archivo(self):
        texto = carrito.cart_text({"text": "Es para regalo", "product_items": [
            {"product_retailer_id": "101", "quantity": 2, "item_price": 26000, "currency": "COP"},
            {"product_retailer_id": "302", "quantity": 1, "item_price": 48000, "currency": "COP"},
        ]})
        assert texto == "[Carrito] 2 × Sal de oro ($26.000 COP), 1 × Kit de 2 mezclas ($48.000 COP) · Nota: Es para regalo"

    def test_kits_con_las_mismas_mezclas_se_juntan(self):
        items = [{"kit": ["sal_de_oro", "sal_de_sol"], "cantidad": 1}, {"producto": "sal_chilemon", "cantidad": 1},
                 {"kit": ["sal_de_sol", "sal_de_oro"], "cantidad": 1}, {"kit": ["sal_de_oro", "sal_chilemon"], "cantidad": 1}]
        assert carrito.merge_kits(items) == [
            {"kit": ["sal_de_oro", "sal_de_sol"], "cantidad": 2}, {"producto": "sal_chilemon", "cantidad": 1},
            {"kit": ["sal_de_oro", "sal_chilemon"], "cantidad": 1},
        ]

    def test_el_archivo_real_tiene_todos_los_productos(self):
        """contenido/catalogo_whatsapp.yaml lista cada producto de Especia (con o sin ID todavía)."""
        import yaml
        from app.flows import ordered_mix_ids

        reales = yaml.safe_load((carrito.Path(carrito.__file__).parent.parent / "contenido/catalogo_whatsapp.yaml")
                                .read_text(encoding="utf-8"))
        assert set(reales) == {*ordered_mix_ids(), "kit_mini", "kit_2", "kit_3", "kit_4", "kit_5", "kit_6"}


# ── Conversación ──────────────────────────────────────────────────────────────

class TestConversacion:
    def test_carrito_sin_kits_pregunta_la_ciudad(self, client, mocks):
        carrito_(client, ("101", 2, 26000), ("105", 1, 26000))
        texto = ultimo_texto(mocks)
        assert texto == get_step("P6C")["texto_ciudad"]
        assert "Perfecto" not in texto  # no repite el arranque de P7
        conv = load_conversation(REMITENTE)
        assert conv.paso == "P7"
        assert conv.datos["pedido"] == [{"producto": "sal_de_oro", "cantidad": 2}, {"producto": "sal_chilemon", "cantidad": 1}]
        mocks["notify"].assert_not_called()

    def test_con_datos_de_envio_va_directo_al_resumen_con_los_precios_de_especia(self, client, mocks):
        con_envio_guardado()
        carrito_(client, ("101", 2, 26000))
        _, resumen, botones = mocks["buttons"].call_args.args
        assert resumen.startswith("¡Me llegó tu carrito! 🧂\n\nEste es tu pedido:")
        assert "• 2 × Sal de oro — $52.000" in resumen and "*Total: $64.000*" in resumen
        assert [b["id"] for b in botones] == ["p8_confirmar", "p8_cambiar"]
        assert load_conversation(REMITENTE).paso == "P8"

    def test_un_kit_pregunta_sus_mezclas_y_sigue_a_la_ciudad(self, client, mocks):
        carrito_(client, ("302", 1, 48000))
        assert ultimo_texto(mocks).startswith("¡Me llegó tu carrito! 🧂\n\nTu kit de 2 mezclas: ¿cuáles quieres? 🎁")
        assert load_conversation(REMITENTE).paso == "P4C"

        escribir(client, "oro y sol")
        mocks["order"].assert_not_called()  # los nombres cortos se reconocen sin Claude
        assert "¿A qué ciudad" in ultimo_texto(mocks)
        assert load_conversation(REMITENTE).datos["pedido"] == [{"kit": ["sal_de_oro", "sal_de_sol"], "cantidad": 1}]

    def test_dos_kits_se_arman_uno_a_la_vez_con_sabores_distintos(self, client, mocks):
        con_envio_guardado()
        carrito_(client, ("302", 2, 48000), ("101", 1, 26000))
        assert "Tu carrito trae 2 kits 🎁" in ultimo_texto(mocks)

        escribir(client, "oro y sol")
        assert ultimo_texto(mocks).startswith("¡Anotado! ✨ Ahora el kit 2 de 2, de 2 mezclas")
        assert load_conversation(REMITENTE).paso == "P4C"

        escribir(client, "chilemon y vid")
        resumen = mocks["buttons"].call_args.args[1]
        assert "• 1 × Sal de oro — $26.000" in resumen
        assert "• Kit de 2 mezclas (Sal de oro, Sal de sol) — $48.000" in resumen
        assert "• Kit de 2 mezclas (Sal chilemon, Sal de la vid) — $48.000" in resumen
        assert "Subtotal: $122.000" in resumen
        assert "carrito" not in load_conversation(REMITENTE).datos

    def test_dos_kits_iguales_se_juntan_en_el_resumen(self, client, mocks):
        con_envio_guardado()
        carrito_(client, ("302", 2, 48000))
        escribir(client, "oro y sol")
        escribir(client, "sol y oro")
        assert "• 2 × Kit de 2 mezclas (Sal de oro, Sal de sol) — $96.000" in mocks["buttons"].call_args.args[1]

    def test_kit_con_mezclas_de_menos_vuelve_a_preguntar_el_mismo_kit(self, client, mocks):
        carrito_(client, ("303", 1, 70000))
        mocks["order"].return_value = None  # sin Claude
        escribir(client, "oro y sol")
        assert "Tu kit es de 3 mezclas y me nombraste 2" in ultimo_texto(mocks)
        assert load_conversation(REMITENTE).paso == "P4C"

    def test_precio_distinto_pasa_a_juanita_sin_cobrar(self, client, mocks):
        carrito_(client, ("302", 1, 47000), nota="Para el sábado")
        texto = ultimo_texto(mocks)
        assert texto in (get_step("P6H")["texto"], get_step("P6HF")["texto"])
        assert "47" not in texto  # al cliente no se le habla de errores de precio
        conv = load_conversation(REMITENTE)
        assert conv.en_traspaso and conv.traspaso["motivo"] == "carrito"
        assert "pedido" not in conv.datos
        asunto, ficha = mocks["notify"].call_args.args
        assert "Carrito del catálogo para revisar" in asunto
        assert "el catálogo muestra $47.000 COP y Especia cobra $48.000" in ficha
        assert "Nota del cliente: Para el sábado" in ficha
        mocks["buttons"].assert_not_called()

    def test_producto_desconocido_pasa_a_juanita(self, client, mocks):
        carrito_(client, ("999", 1, 26000))
        assert load_conversation(REMITENTE).traspaso["motivo"] == "carrito"
        assert "ID 999" in mocks["notify"].call_args.args[1]

    def test_en_traspaso_el_carrito_no_recibe_respuesta(self, client, mocks):
        carrito_(client, ("999", 1, 26000))
        mocks["text"].reset_mock()
        carrito_(client, ("101", 1, 26000))
        mocks["text"].assert_not_called()

    def test_el_carrito_queda_en_el_archivo_de_chats(self, client, mocks):
        from app import archivo

        registros = []
        original = archivo.record
        archivo.record = lambda remitente, quien, texto: registros.append(texto) or original(remitente, quien, texto)
        try:
            carrito_(client, ("101", 1, 26000))
        finally:
            archivo.record = original
        assert "[Carrito] 1 × Sal de oro ($26.000 COP)" in registros


# ── Archivo de precios para Commerce Manager ──────────────────────────────────

class TestArchivoDePrecios:
    def test_trae_el_precio_de_especia_de_cada_producto_con_id(self, client):
        respuesta = client.get("/catalogo/precios.csv")
        assert respuesta.status_code == 200
        assert respuesta.headers["content-type"].startswith("text/csv")
        filas = respuesta.text.splitlines()
        assert filas[0] == "id,price"
        assert sorted(filas[1:]) == sorted([
            '"200",60000.00 COP', '"302",48000.00 COP', '"303",70000.00 COP', '"306",133000.00 COP',
            '"105",26000.00 COP', '"101",26000.00 COP', '"102",26000.00 COP',
        ])

    def test_productos_sin_id_no_van(self):
        assert "kit_4" not in IDS and len(carrito.price_feed().splitlines()) == 1 + 7

    def test_sin_ids_solo_trae_el_encabezado(self, tmp_path, monkeypatch):
        monkeypatch.setattr(carrito, "_RUTA", tmp_path / "no_existe.yaml")
        assert carrito.price_feed() == "id,price\n"

    def test_cambia_con_precios_yaml(self, monkeypatch):
        monkeypatch.setattr(carrito, "kit_price", lambda size: 50_000 if size == 2 else None)
        assert '"302",50000.00 COP' in carrito.price_feed()


class TestArchivoReal:
    """contenido/catalogo_whatsapp.yaml con los IDs de Commerce Manager (catálogo «Saboryarte - WhatsApp»)."""

    @pytest.fixture(autouse=True)
    def archivo_real(self, monkeypatch):
        monkeypatch.setattr(carrito, "_RUTA", carrito.Path(carrito.__file__).parent.parent / "contenido/catalogo_whatsapp.yaml")

    def test_los_12_productos_tienen_id_y_precio(self):
        filas = carrito.price_feed().splitlines()
        assert len(filas) == 1 + 12
        assert '"kit-x2",48000.00 COP' in filas and '"mezcla-tierra-de-fuego",26000.00 COP' in filas

    def test_un_carrito_con_los_precios_del_catalogo_no_tiene_problemas(self):
        cart = carrito.read_cart({"product_items": [
            {"product_retailer_id": "kit-x2", "quantity": 1, "item_price": 48000, "currency": "COP"},
            {"product_retailer_id": "sal-de-oro", "quantity": 2, "item_price": 26000, "currency": "COP"},
            {"product_retailer_id": "kit-mini", "quantity": 1, "item_price": 60000, "currency": "COP"},
        ]})
        assert cart.problemas == []
        assert cart.kits == [2]
        assert cart.listos == [{"producto": "sal_de_oro", "cantidad": 2}, {"producto": "kit_mini", "cantidad": 1}]
