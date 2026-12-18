import logging
import time
import requests

from src.config import (
    REQUEST_DELAY_SECONDS,
    SEARCH_COUNTRY,
    SEARCH_LANGUAGE,
    SERPER_API_KEY,
    SERPER_PLACES_URL,
    validar_chave_serper,
)
from src.db import conectar_banco, formatar_celular_br, inserir_lead_se_nao_existir


def coletar_leads_por_nicho(nicho: str, cidade: str, paginas: int = 1, apenas_sem_site: bool = True) -> int:
    """Coleta estabelecimentos comerciais por nicho e cidade usando a API Serper Places."""
    if not validar_chave_serper():
        return 0

    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json",
    }

    conn = conectar_banco()
    session = requests.Session()
    session.headers.update(headers)

    inseridos = 0
    query = f"{nicho} em {cidade}"
    logging.info(f"🔎 Coletando leads para: '{query}' ({paginas} página(s))")

    try:
        for pagina in range(1, paginas + 1):
            payload = {
                "q": query,
                "gl": SEARCH_COUNTRY,
                "hl": SEARCH_LANGUAGE,
                "page": pagina,
            }

            try:
                resposta = session.post(SERPER_PLACES_URL, json=payload, timeout=15)
                resposta.raise_for_status()
                lugares = resposta.json().get("places", [])
            except requests.RequestException as exc:
                logging.warning(f"Erro na requisição da página {pagina}: {exc}")
                break

            if not lugares:
                logging.info(f"Nenhum resultado adicional na página {pagina}.")
                break

            for lugar in lugares:
                if apenas_sem_site and lugar.get("website"):
                    continue

                nome = lugar.get("title", "").strip()
                if not nome:
                    continue

                endereco = lugar.get("address", "")
                nota = lugar.get("rating")
                telefone_bruto = lugar.get("phoneNumber", "")

                tel_celular, link_wa = formatar_celular_br(telefone_bruto)
                telefone_final = tel_celular if tel_celular != "não encontrado" else (telefone_bruto or "não encontrado")

                if inserir_lead_se_nao_existir(conn, nome, endereco, nota, telefone_final, link_wa):
                    inseridos += 1
                    logging.info(f"✅ Salvo: {nome} | Tel: {telefone_final}")

            if pagina < paginas:
                time.sleep(REQUEST_DELAY_SECONDS)
    finally:
        session.close()
        conn.close()

    logging.info(f"🏁 Coleta finalizada! {inseridos} novos leads adicionados ao banco.")
    return inseridos
