import logging
import re
import sqlite3
from pathlib import Path
from typing import Optional, Tuple

from src.config import DB_PATH


def conectar_banco(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = DELETE;")
    inicializar_schema(conn)
    return conn


def inicializar_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            endereco TEXT,
            nota REAL,
            telefone TEXT DEFAULT 'não encontrado',
            whatsapp TEXT DEFAULT 'não encontrado',
            redes_sociais TEXT DEFAULT 'não encontrado',
            status TEXT DEFAULT 'Novo'
        );

        CREATE TABLE IF NOT EXISTS lid_map (
            lid TEXT PRIMARY KEY,
            jid TEXT NOT NULL
        );
        """
    )
    conn.commit()


def formatar_celular_br(telefone_bruto: Optional[str]) -> Tuple[str, str]:
    """
    Normaliza um número brasileiro e verifica se é celular válido (11 dígitos com 9).
    Retorna (telefone_formatado, link_wa) ou ('não encontrado', 'não encontrado').
    """
    if not telefone_bruto:
        return "não encontrado", "não encontrado"

    digitos = re.sub(r"\D", "", telefone_bruto)
    if digitos.startswith("55") and len(digitos) >= 12:
        digitos = digitos[2:]

    if len(digitos) == 11 and digitos[2] == "9":
        ddd = digitos[:2]
        prefixo = digitos[2:7]
        sufixo = digitos[7:]
        return f"({ddd}) {prefixo}-{sufixo}", f"https://wa.me/55{digitos}"

    return "não encontrado", "não encontrado"


def eh_celular_valido(telefone: Optional[str]) -> bool:
    tel, _ = formatar_celular_br(telefone)
    return tel != "não encontrado"


def extrair_cidade(endereco: Optional[str]) -> str:
    if not endereco:
        return ""
    try:
        return endereco.split(",")[-1].split("-")[0].strip()
    except Exception:
        return ""


def inserir_lead_se_nao_existir(
    conn: sqlite3.Connection,
    nome: str,
    endereco: str,
    nota: Optional[float],
    telefone: str,
    whatsapp: str,
) -> bool:
    cursor = conn.cursor()
    existente = cursor.execute(
        "SELECT id FROM leads WHERE LOWER(nome) = LOWER(?) AND LOWER(COALESCE(endereco, '')) = LOWER(?)",
        (nome.strip(), (endereco or "").strip()),
    ).fetchone()

    if existente:
        return False

    cursor.execute(
        """
        INSERT INTO leads (nome, endereco, nota, telefone, whatsapp, redes_sociais, status)
        VALUES (?, ?, ?, ?, ?, 'não encontrado', 'Novo')
        """,
        (nome.strip(), endereco.strip(), nota, telefone, whatsapp),
    )
    conn.commit()
    logging.debug(f"Lead inserido: {nome}")
    return True
