TRANSLATIONS = {
    "Basque (Euskara Batua)": {
        "no_results": (
            "Ez dut bat datorren dokumenturik aurkitu "
            "sample_mflix datu-basean."
        ),
        "error": "Errore bat gertatu da.",
        "success": "Eragiketa behar bezala burutu da.",
        "cancelled": "Eragiketa bertan behera utzi da.",
    },

    "Spanish": {
        "no_results": (
            "No he encontrado documentos coincidentes "
            "en la base de datos sample_mflix."
        ),
        "error": "Se ha producido un error.",
        "success": "La operación se ha completado correctamente.",
        "cancelled": "La operación ha sido cancelada.",
    },

    "English": {
        "no_results": (
            "I couldn't find matching documents "
            "in sample_mflix."
        ),
        "error": "An error occurred.",
        "success": "The operation completed successfully.",
        "cancelled": "The operation was cancelled.",
    },
}


def get_message(language, key):
    messages = TRANSLATIONS.get(
        language,
        TRANSLATIONS["English"]
    )

    return messages[key]