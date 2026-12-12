"""Adaptadores de sincronización entre la instancia local/Desktop y la web."""

from __future__ import annotations

from modular_learning.infrastructure.sync.cliente_nube import (
    CLAVE_CONFIG_SYNC,
    ClienteSyncNube,
    ErrorSyncNube,
)

__all__ = ["CLAVE_CONFIG_SYNC", "ClienteSyncNube", "ErrorSyncNube"]
