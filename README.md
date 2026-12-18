# B2B Lead Enrichment Pipeline

Pipeline modular de **ETL (Extração, Transformação e Carga)** em **Python** para coleta, normalização e enriquecimento de dados comerciais B2B por nicho e cidade, com persistência em **SQLite**.

O projeto automatiza o saneamento de bases comerciais — resolvendo um problema clássico da prospecção B2B, onde estabelecimentos cadastram telefones fixos em diretórios públicos, mas atendem clientes via WhatsApp e redes sociais.

> **Arquitetura desacoplada:** Este pipeline gera e mantém o mesmo schema SQLite (`database/schema.sql`) consumido pelo agente de atendimento em Node.js (`whatsapp-ai-sales-agent`), permitindo rodar a captação de dados e a automação de conversas de forma independente.

---

## Principais funcionalidades e decisões de engenharia

* **Coleta segmentada por nicho e localidade (`base_collector.py`):** Consome o endpoint `/places` da API Serper.dev com paginação, filtro opcional para empresas sem website cadastrado e prevenção de duplicatas por nome e endereço no SQLite.
* **Enriquecimento inteligente de WhatsApp (`whatsapp_enricher.py`):**
  * Identifica automaticamente registros sem telefone, com números fixos ou sem link `wa.me` válido — funciona para qualquer DDD do Brasil.
  * Executa buscas combinando nome comercial, cidade e operadores (`"whatsapp" OR "wa.me" OR "api.whatsapp.com"`).
  * Aplica **Regex** focado em celulares brasileiros (DDD + dígito `9` + 8 dígitos), descartando telefones fixos e priorizando o `TARGET_DDD` definido no `.env`.
  * Atualiza simultaneamente a coluna visual `telefone` (`(DD) 9XXXX-XXXX`) e a coluna acionável `whatsapp` (`https://wa.me/55...`).
* **Extração limpa de redes sociais (`social_enricher.py`):** Identifica perfis oficiais no Instagram e Facebook filtrando rotas internas das plataformas (`p`, `reel`, `stories`, `explore`, `groups`, `login`, etc.) para salvar apenas URLs raiz válidas.
* **Execução modular via CLI (`main.py`):** Interface com `argparse` para executar o pipeline completo (`--step all`) ou rodar etapas isoladas (`collect`, `whatsapp`, `social`) sobre uma base já existente.
* **Eficiência de rede e integridade no SQLite:** Reaproveita conexões HTTP com `requests.Session`, aplica cadência configurável entre requisições (`REQUEST_DELAY_SECONDS`) e opera o SQLite com `PRAGMA journal_mode = DELETE` para evitar arquivos auxiliares (`-wal`/`-shm`) ao compartilhar o `.db` entre serviços.

---

## Stack utilizada

| Camada | Tecnologia |
| :--- | :--- |
| Linguagem | Python 3.10+ |
| Consumo de API | `requests` (`requests.Session`) + Serper.dev API |
| Parsing e Validação | Expressões Regulares (`re`) e normalização de strings |
| Persistência | SQLite (`sqlite3` nativo) |
| CLI e Configuração | `argparse`, `logging`, `python-dotenv` |

---

## Estrutura do projeto

```text
b2b-lead-enrichment-pipeline/
├── database/
│   └── schema.sql                   # Schema SQLite compartilhado com o agente Node.js
├── src/
│   ├── __init__.py
│   ├── config.py                    # Carregamento do .env e configuração de logs
│   ├── db.py                        # Conexão SQLite, deduplicação e validação de celulares
│   ├── extractors/
│   │   ├── __init__.py
│   │   ├── base_collector.py        # Coleta inicial por nicho e cidade (/places)
│   │   ├── social_enricher.py       # Enriquecimento de Instagram e Facebook (/search)
│   │   └── whatsapp_enricher.py     # Caçada de celulares válidos via Regex (/search)
│   └── main.py                      # Orquestrador CLI do pipeline
├── .env
