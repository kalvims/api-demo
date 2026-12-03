from __future__ import annotations

import logging
import time
from types import TracebackType
from typing import Any

import httpx
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from api_demo.domain.exceptions import AutenticacaoFonteExternaError, FonteExternaError

logger = logging.getLogger(__name__)

HEADER_CHAVE = "chave-api-dados"
TENTATIVAS_MAXIMAS = 4


class ErroTemporario(FonteExternaError):
    """Falha potencialmente transitória (429/5xx/timeout): vale nova tentativa."""


class PortalTransparenciaClient:
    """Cliente HTTP da API do Portal da Transparência.

    Cuida de autenticação por chave no header, retentativa com *backoff*
    exponencial e de uma pausa entre chamadas para respeitar o limite de
    requisições da API (~400/min, ~700/min entre 00h e 06h).
    """

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.portaldatransparencia.gov.br",
        timeout_seconds: float = 30.0,
        request_delay_seconds: float = 0.2,
        client: httpx.Client | None = None,
    ) -> None:
        self._api_key = api_key
        self._delay = max(request_delay_seconds, 0.0)
        self._ultima_chamada = 0.0
        self._client = client or httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            headers={
                HEADER_CHAVE: api_key,
                "Accept": "application/json",
                "User-Agent": "api-demo/1.0 (+https://github.com)",
            },
        )

    def __enter__(self) -> PortalTransparenciaClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def close(self) -> None:
        self._client.close()

    def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        """Executa um GET e devolve o JSON decodificado.

        Levanta `AutenticacaoFonteExternaError` em 401/403 e `FonteExternaError`
        nos demais erros, mantendo as exceções do HTTPX fora das camadas superiores.
        """
        if not self._api_key:
            raise AutenticacaoFonteExternaError(
                "PORTAL_API_KEY não configurada. Cadastre-se em "
                "https://portaldatransparencia.gov.br/api-de-dados/cadastrar-email"
            )
        return self._get_com_retry(path, params)

    @retry(
        retry=retry_if_exception_type(ErroTemporario),
        stop=stop_after_attempt(TENTATIVAS_MAXIMAS),
        wait=wait_exponential(multiplier=1, min=1, max=20),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    def _get_com_retry(self, path: str, params: dict[str, Any] | None) -> Any:
        self._aguardar_rate_limit()
        try:
            resposta = self._client.get(path, params=params)
        except httpx.TimeoutException as exc:
            raise ErroTemporario(f"tempo esgotado em GET {path}: {exc}") from exc
        except httpx.TransportError as exc:
            raise ErroTemporario(f"falha de rede em GET {path}: {exc}") from exc

        self._validar(resposta, path)
        try:
            return resposta.json()
        except ValueError as exc:
            raise FonteExternaError(
                f"resposta não-JSON em GET {path}: {resposta.text[:200]}"
            ) from exc

    @staticmethod
    def _validar(resposta: httpx.Response, path: str) -> None:
        status = resposta.status_code
        if status < 400:
            return
        if status in (401, 403):
            raise AutenticacaoFonteExternaError(
                f"chave de API recusada pela origem (HTTP {status})", status_code=status
            )
        if status == 429 or status >= 500:
            raise ErroTemporario(
                f"origem indisponível em GET {path} (HTTP {status})", status_code=status
            )
        raise FonteExternaError(
            f"requisição inválida em GET {path} (HTTP {status}): {resposta.text[:200]}",
            status_code=status,
        )

    def _aguardar_rate_limit(self) -> None:
        if not self._delay:
            return
        espera = self._delay - (time.monotonic() - self._ultima_chamada)
        if espera > 0:
            time.sleep(espera)
        self._ultima_chamada = time.monotonic()
