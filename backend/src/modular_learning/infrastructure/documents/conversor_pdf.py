"""Adaptador compuesto de ConversorPdfPort con prioridad configurable."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from modular_learning.core.ports.conversor_pdf import ConversorPdfPort
from modular_learning.infrastructure.documents.conversor_libreoffice import ConversorLibreOffice
from modular_learning.infrastructure.documents.conversor_office_windows import (
    ConversorOfficeWindows,
)


class ConversorPdfCompuesto(ConversorPdfPort):
    """Intenta convertir documentos a PDF recorriendo una lista ordenada de conversores."""

    def __init__(self, conversores: Sequence[ConversorPdfPort] | None = None) -> None:
        if conversores is not None:
            self.conversores = list(conversores)
        else:
            lista: list[ConversorPdfPort] = [ConversorLibreOffice()]
            if sys.platform == "win32":
                lista.append(ConversorOfficeWindows())
            self.conversores = lista

    def convertir_a_pdf(self, ruta_archivo: str) -> str | None:
        for conversor in self.conversores:
            ruta_pdf = conversor.convertir_a_pdf(ruta_archivo)
            if ruta_pdf:
                return ruta_pdf
        return None

    def borrar_temporal(self, ruta_pdf: str) -> None:
        if not ruta_pdf:
            return
        for conversor in self.conversores:
            conversor.borrar_temporal(ruta_pdf)


__all__ = ["ConversorPdfCompuesto"]
