from __future__ import annotations

import logging
from typing import List, Dict, Any

from src.api.deter_client import DETERClient

logger = logging.getLogger("orbital_sentinel.api.inpe_client")


class INPEClient:
    """Cliente de alertas do INPE.

    Antes gerava alertas aleatórios ("mock"); agora delega ao DETERClient, que consome o
    feed público REAL do INPE DETER (TerraBrasilis WFS). Mantém a assinatura
    `get_latest_alerts(count)` e o mesmo formato de dicionário esperado pelo mapa ao vivo.
    """

    def __init__(self, config: dict):
        self.config = config
        self.deter = DETERClient(config)

    def get_latest_alerts(self, count: int = 15) -> List[Dict[str, Any]]:
        """Retorna os alertas de desmatamento/degradação REAIS mais recentes do INPE DETER."""
        try:
            alerts = self.deter.get_latest_alerts(count)
            logger.info(f"INPEClient retornou {len(alerts)} alertas DETER reais.")
            return alerts
        except Exception as e:
            logger.error(f"Falha ao obter alertas DETER reais: {e}")
            return []
