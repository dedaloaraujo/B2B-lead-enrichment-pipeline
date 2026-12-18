import argparse
import logging

from src.config import configurar_logging
from src.extractors.base_collector import coletar_leads_por_nicho
from src.extractors.social_enricher import enriquecer_redes_sociais
from src.extractors.whatsapp_enricher import enriquecer_whatsapp


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Pipeline ETL de coleta e enriquecimento de leads B2B em SQLite."
    )
    parser.add_argument(
        "--step",
        choices=["collect", "whatsapp", "social", "all"],
        default="all",
        help="Etapa do pipeline a executar (padrão: all).",
    )
    parser.add_argument("--niche", type=str, help="Nicho comercial para coleta (ex: 'Clinica odontologica').")
    parser.add_argument("--city", type=str, help="Cidade/UF para coleta (ex: 'Maceio, AL').")
    parser.add_argument("--pages", type=int, default=1, help="Quantidade de páginas na coleta inicial (padrão: 1).")
    parser.add_argument(
        "--include-with-site",
        action="store_true",
        help="Inclui também empresas que já possuem website cadastrado.",
    )
    return parser.parse_args()


def main() -> None:
    configurar_logging()
    args = parse_args()

    if args.step in ("collect", "all"):
        if args.niche and args.city:
            coletar_leads_por_nicho(
                nicho=args.niche,
                cidade=args.city,
                paginas=args.pages,
                apenas_sem_site=not args.include_with_site,
            )
        elif args.step == "collect":
            logging.error("❌ Para a etapa 'collect', informe --niche e --city.")
            return

    if args.step in ("whatsapp", "all"):
        enriquecer_whatsapp()

    if args.step in ("social", "all"):
        enriquecer_redes_sociais()


if __name__ == "__main__":
    main()
