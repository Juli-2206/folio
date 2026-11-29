"""Cálculo de días hábiles (lunes a viernes).

Nota: no descuenta festivos. Para incluirlos, basta con agregar las fechas a FESTIVOS.
"""
from datetime import date, timedelta

FESTIVOS: set[date] = set()


def es_habil(dia: date) -> bool:
    return dia.weekday() < 5 and dia not in FESTIVOS


def dias_habiles(inicio: date, fin: date) -> int:
    """Días hábiles entre inicio y fin, ambos incluidos (0 si fin < inicio)."""
    total, dia = 0, inicio
    while dia <= fin:
        total += es_habil(dia)
        dia += timedelta(days=1)
    return total


def sumar_habiles(dia: date, cantidad: int) -> date:
    """Avanza `cantidad` días hábiles desde `dia`."""
    while cantidad > 0:
        dia += timedelta(days=1)
        if es_habil(dia):
            cantidad -= 1
    return dia
