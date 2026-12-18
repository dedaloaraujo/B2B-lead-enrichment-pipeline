import logging
import re
import time
from typing import Tuple
import requests

from src.config import (
    REQUEST_DELAY_SECONDS,
    SEARCH_COUNTRY,
    SEARCH_LANGUAGE,
    SERPER_API_KEY,
    SERPER_SEARCH_URL,
    TARGET_DDD,
    validar_chave_serper,
)
from src.db import conectar_banco, eh_celular_valido, extrair_cidade

# Captura celulares brasileiros (DDD + 9 + 8 dígitos) em links wa.me e textos livres
PADRAO_CELULAR_BR = re.compile(
    r"(?:(?:\+|00)?55[\s-]?)?\(?([1-9]{2})\)?[\s-]?(9[\s-]?\d{4})[\s-]?(\d{4})"
)


def buscar_whatsapp_celular(session: requests.Session, nome: str, endereco: str) -> Tuple[str, str]:
    """Procura um número de celular/WhatsApp válido nos resultados de busca, ignorando telefones fixos."""
    cidade = extrair_cidade(endereco)
    payload = {
        "q": f'"{nome}" {cidade} "whatsapp" OR "wa.me" OR "api.whatsapp.com"'.strip(),
        "num": 10,
        "gl": SEARCH_COUNTRY,
        "hl": SEARCH_LANGUAGE,
    }

    try:
        resposta = session.post(SERPER_SEARCH_URL, json=payload, timeout=15)
        resposta.raise_for_status()
        resultados = resposta.json().get("organic", [])

        bloco_texto = " ".join(
            f"{item.get('snippet', '')} {item.get('link', '')}" for item in resultados
        )

        candidatos = PADRAO_CELULAR_BR.findall(bloco_texto)
        melhor_fallback = None

        for ddd, prefixo_bruto, sufixo in candidatos:
            prefixo = prefixo_bruto.replace(" ", "").replace("-", "")
            if not prefixo.startswith("9"):
                continue

            telefone_fmt = f"({ddd}) {prefixo}-{sufixo}"
            link_wa = f"https://wa.me/55{ddd}{prefixo}{sufixo}"

            # Prioriza o DDD configurado no .env, caso informado
            if TARGET_DDD and ddd == TARGET_DDD:
                return telefone_fmt, link_wa

            if melhor_fallback is None:
                melhor_fallback = (telefone_fmt, link_wa)

        if melhor_fallback:
            return melhor_fallback
    except requests.RequestException as exc:
        logging.warning(f"Erro ao buscar WhatsApp para '{nome}': {exc}")

    return "não encontrado", "não encontrado"


def enriquecer_whatsapp() -> int:
    if not validar_chave_serper():
        return 0

    conn = conectar_banco()
    cursor = conn.cursor()
    todos_leads = cursor.execute("SELECT id, nome, endereco, telefone, whatsapp FROM leads").fetchall()

    # Filtra leads sem número, com telefone fixo ou sem link wa.me válido
    leads_pendentes = [
        lead
        for lead in todos_leads
        if not eh_celular_valido(lead["telefone"]) or not str(lead["whatsapp"] or "").startswith("https://wa.me/")
    ]

    total = len(leads_pendentes)
    if total == 0:
        logging.info("✨ Todos os leads já possuem celulares e links WhatsApp válidos.")
        conn.close()
        return 0

    logging.info(f"🔍 Iniciando busca de WhatsApp para {total} lead(s) com fixo ou sem número...")

    session = requests.Session()
    session.headers.update({"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"})
    sucessos = 0

    try:
        for idx, lead in enumerate(leads_pendentes, 1):
            logging.info(f"[{idx}/{total}] Buscando WhatsApp: {lead['nome']} (Atual: {lead['telefone']})")
            novo_telefone, novo_link = buscar_whatsapp_celular(
                session, lead["nome"], lead["endereco"] or ""
            )

            if novo_telefone != "não encontrado":
                cursor.execute(
                    "UPDATE leads SET telefone = ?, whatsapp = ? WHERE id = ?",
                    (novo_telefone, novo_link, lead["id"]),
                )
                conn.commit()
                sucessos += 1
                logging.info(f"✅ Atualizado: {novo_telefone} | {novo_link}")
            else:
                logging.info("⏭️ Nenhum celular encontrado. Mantendo registro atual.")

            time.sleep(REQUEST_DELAY_SECONDS)
    finally:
        session.close()
        conn.close()

    logging.info(f"🏁 Enriquecimento de WhatsApp concluído! {sucessos}/{total} empresas atualizadas.")
    return sucessos
