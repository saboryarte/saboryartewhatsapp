"""Pedir el catálogo: «catálogo», «todos los productos»… llevan al botón «Ver catálogo» de WhatsApp (paso PK)."""
import asyncio
from unittest.mock import AsyncMock

import pytest

from app import whatsapp
from app.archivo import outgoing_text
from app.flows import get_step
from app.greetings import is_catalog_request
from app.state import load_conversation
from tests.test_bold import REMITENTE, client, elegir, escribir, mocks  # noqa: F401


@pytest.fixture
def catalogo(monkeypatch):
    enviar = AsyncMock(return_value=True)
    monkeypatch.setattr("app.router.send_catalog", enviar)
    return enviar


class TestReconoceElPedido:
    @pytest.mark.parametrize("texto", [
        "Catalogo", "Catálogo", "CATÁLOGO!!", "catálogo 🙏", "el catálogo", "Me mandas el catálogo?",
        "¿Tienen catálogo?", "quiero ver el catalogo por favor", "Todos los productos", "todos sus productos",
        "Quiero ver todas las mezclas", "productos", "Ver productos", "PDF", "pdf", "el PDF", "Tienen PDF?",
        "me mandas el pdf de los productos?", "Productos",
    ])
    def test_pide_el_catalogo(self, texto):
        assert is_catalog_request(texto)

    @pytest.mark.parametrize("texto", [
        "hola", "quiero pedir 2 de sal de oro", "todos", "productos naturales?", "menú",
        "el catálogo dice 48 mil pero en el resumen me cobraron 50 mil",
        "te envié el PDF del comprobante", "ahí va el pdf de la transferencia", "el pdf del pago",
        "adjunto pdf", "me mandas la factura en pdf?",
    ])
    def test_no_pide_el_catalogo(self, texto):
        assert not is_catalog_request(texto)


class TestEnviaElCatalogo:
    @pytest.mark.parametrize("texto", ["Catalogo", "Catálogo", "todos los productos", "Productos", "PDF"])
    def test_escribir_catalogo_envia_el_boton(self, client, mocks, catalogo, texto):
        escribir(client, texto)
        catalogo.assert_called_once_with(REMITENTE, get_step("PK")["texto"])
        mocks["ask"].assert_not_called()
        conv = load_conversation(REMITENTE)
        assert conv.paso == "PK" and conv.flujo_activo == "compra"
        assert conv.historial[-1]["content"] == get_step("PK")["texto"]

    def test_a_mitad_del_pedido_no_se_toma_como_productos(self, client, mocks, catalogo, monkeypatch):
        extraer = AsyncMock()
        monkeypatch.setattr("app.router.extract_order", extraer)
        elegir(client, "p1_pedido", "list_reply")
        escribir(client, "catálogo")
        catalogo.assert_called_once()
        extraer.assert_not_called()
        assert load_conversation(REMITENTE).paso == "PK"

    def test_si_meta_lo_rechaza_muestra_las_opciones_de_compra(self, client, mocks, catalogo):
        catalogo.return_value = False
        escribir(client, "catálogo")
        assert mocks["buttons"].call_args.args[1] == get_step("P1")["texto"]
        assert load_conversation(REMITENTE).paso == "P1"

    def test_claude_lleva_al_catalogo_en_un_mensaje_largo(self, client, mocks, catalogo):
        mocks["ask"].return_value = "IR:catalogo"
        escribir(client, "hola buenas, me podrías mostrar todo lo que venden con fotos y precios para escoger?")
        catalogo.assert_called_once_with(REMITENTE, get_step("PK")["texto"])
        assert load_conversation(REMITENTE).paso == "PK"

    def test_en_traspaso_no_responde(self, client, mocks, catalogo):
        elegir(client, "menu_regalo", "list_reply")
        escribir(client, "catálogo")
        catalogo.assert_not_called()

    def test_una_pregunta_despues_llega_con_atajos(self, client, mocks, catalogo):
        escribir(client, "catálogo")
        escribir(client, "¿cuánto se demora el envío a Cali?")
        assert mocks["buttons"].call_args.args[1] == "respuesta de Claude"


class TestMensaje:
    def test_formato_para_meta(self, monkeypatch):
        enviado = AsyncMock(return_value=True)
        monkeypatch.setattr(whatsapp, "_send", enviado)
        assert asyncio.run(whatsapp.send_catalog(REMITENTE, "Mira nuestro catálogo"))
        assert enviado.call_args.args == (REMITENTE, {
            "type": "interactive",
            "interactive": {"type": "catalog_message", "body": {"text": "Mira nuestro catálogo"},
                            "action": {"name": "catalog_message"}},
        })

    def test_archivo_legible(self):
        mensaje = {"type": "interactive", "interactive": {
            "type": "catalog_message", "body": {"text": "Mira nuestro catálogo"}, "action": {"name": "catalog_message"}}}
        assert outgoing_text(mensaje) == "Mira nuestro catálogo\n[Botón «Ver catálogo»]"


class TestNoSeAnuncia:
    def test_ningun_mensaje_menciona_el_catalogo_salvo_el_suyo(self):
        """El catálogo es para quien lo pide escribiendo: el saludo, el menú y los demás pasos no lo nombran."""
        import json
        from pathlib import Path

        from app.greetings import WELCOME_MESSAGES, normalize_text
        raiz = Path(__file__).resolve().parent.parent
        mensajes = json.loads((raiz / "app/flows/mensajes.json").read_text(encoding="utf-8"))
        textos = [(p["id"], p["texto"]) for f in mensajes["flujos"].values() for p in f["pasos"] if p["id"] != "PK"]
        textos += [("bienvenida", t) for t in WELCOME_MESSAGES]
        for paso, texto in textos:
            assert not is_catalog_request(texto) and "catalogo" not in normalize_text(texto), paso


class TestComprobanteEnTransferencia:
    def test_avisar_que_envio_el_pdf_no_manda_el_catalogo(self, client, mocks, catalogo):
        escribir(client, "te mandé el PDF del comprobante")
        catalogo.assert_not_called()
