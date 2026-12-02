import logging

# httpx registra en INFO la URL completa de cada llamada, y algunas llamadas a Meta llevan la llave secreta de la app
# en la URL (oauth/access_token, debug_token). Sus registros quedan en WARNING para que ninguna llave llegue a los logs.
logging.getLogger("httpx").setLevel(logging.WARNING)
