import logging
import time
from typing import Optional
import requests

from src.config import (
    REQUEST_DELAY_SECONDS,
    SEARCH_COUNTRY,
    SEARCH_LANGUAGE,
    SERPER_API_KEY,
    SERPER_SEARCH_URL,
    validar_chave_serper,
)
from src.db import conectar_banco, extrair_cidade

ROTAS_SISTEMA = {
    "p", "reel", "reels", "explore", "tags", "stories", "public", "pages",
    "groups", "photo", "photos", "watch", "share", "category", "login",
    "posts", "events", "directory", "search", "story.php", "profile.php",
}


def extrair_username(link: str, dominio: str) -> Optional[str]:
    partes = link.split(dominio)[-1].split("?")[0].strip("/").split("/")
    if not partes or not partes[0]:
        return None
    username = partes[0].strip()
    if username in ROTAS_SISTEMA:
        return None
    return username


def buscar_redes_sociais(session: requests.Session, nome: str, endereco: str) -> str:
    """Busca links limpos de perfil do Instagram e Facebook via Serper.dev."""
    cidade = extrair_cidade(endereco)
    payload = {
        "q": f"{nome} {cidade} instagram facebook".strip(),
        "num": 5,
        "gl": SEARCH_COUNTRY,
        "hl": SEARCH_LANGUAGE,
    }

    redes = []
    try:
        resposta = session.post(SERPER_SEARCH_URL, json=payload, timeout=15)
        resposta.raise_for_status()
        resultados = resposta.json().get("organic", [])

        for item in resultados:
            link = item.get("link", "").lower()

            if "instagram.com/" in link and not any("Instagram:" in r for r in redes):
                username = extrair_username(link, "instagram.com/")
                if username:
                    redes.append(f"Instagram: https://www.instagram.com/{username}")

            elif "facebook.com/" in link and not any("Facebook:" in r for r in redes):
                username = extrair_username(link, "facebook.com/")
                if username:
                    redes.append(f"Facebook: https://www.facebook.com/{username}")
    except requests.RequestException as exc:
        logging.warning(f"Erro ao buscar redes sociais para '{nome}': {exc}")
        return "não encontrado"

    return " | ".join(redes) if redes else "não encontrado"


def enriquecer_redes_sociais() -> int:
    if not validar_chave_serper():
        return 0

    conn = conectar_banco()
    cursor = conn.cursor()
    leads = cursor.execute(
        """
        SELECT id, nome, endereco
        FROM leads
        WHERE redes_sociais = 'não encontrado' OR redes_sociais IS NULL OR TRIM(redes_sociais) = ''
        """
    ).fetchall()

    total = len(leads)
    if total == 0:
        logging.info("✨ Todos os leads já possuem redes sociais verificadas.")
        conn.close()
        return 0

    logging.info(f"🔍 Iniciando enriquecimento de redes sociais para {total} lead(s)...")

    session = requests.Session()
    session.headers.update({"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"})
    sucessos = 0

    try:
        for idx, lead in enumerate(leads, 1):
            logging.info(f"[{idx}/{total}] Buscando redes: {lead['nome']}")
            resultado = buscar_redes_sociais(session, lead["nome"], lead["endereco"] or "")

            if resultado != "não encontrado":
                cursor.execute(
                    "UPDATE leads SET redes_sociais = ? WHERE id = ?",
                    (resultado, lead["id"]),
                )
                conn.commit()
                sucessos += 1
                logging.info(f"✅ Encontrado: {resultado}")
            else:
                logging.info("⏭️ Nenhuma rede encontrada.")

            time.sleep(REQUEST_DELAY_SECONDS)
    finally:
        session.close()
        conn.close()

    logging.info(f"🏁 Enriquecimento social concluído! {sucessos}/{total} empresas atualizadas.")
    return sucessos
