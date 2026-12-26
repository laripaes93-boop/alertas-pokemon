import json
import os
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BUSCA = "https://tropicaldistribuidora.com.br/produtos"
ARQUIVO = Path("vistos.json")
TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]


def buscar_produtos():
    produtos = {}
    for termo in ("pokemon", "pokémon"):
        links_do_termo = set()
        for pagina in range(1, 31):
            resposta = requests.get(
                BUSCA,
                params={"q": termo, "availability": "in_stock",
                        "per_page": 48, "page": pagina},
                timeout=30,
            )
            resposta.raise_for_status()
            soup = BeautifulSoup(resposta.text, "html.parser")
            novos_na_pagina = 0
            for a in soup.select("h3 a[href*='/produtos/']"):
                link = a["href"]
                nome = a.get_text(strip=True)
                if link in links_do_termo:
                    continue
                links_do_termo.add(link)
                novos_na_pagina += 1
                if re.search(r"pok[eé]mon", nome, re.IGNORECASE):
                    produtos[link] = nome
            if novos_na_pagina == 0:
                break
            time.sleep(2)  # pausa para não sobrecarregar o site
        else:
            raise RuntimeError("Páginas demais: confira o filtro da busca.")
    return produtos


def avisar(texto):
    resposta = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": texto,
              "disable_web_page_preview": True},
        timeout=30,
    )
    if not resposta.ok:
        # não usa raise_for_status para não mostrar o token no log
        raise RuntimeError(f"Telegram recusou: {resposta.text}")


def main():
    atuais = buscar_produtos()
    if not atuais:
        raise RuntimeError("Nenhum produto lido. O site pode ter mudado.")

    if not ARQUIVO.exists():
        avisar(f"Monitor ligado! {len(atuais)} produtos Pokémon em estoque "
               "na Tropical agora. Vou avisar quando aparecer outro.")
    else:
        antigos = set(json.loads(ARQUIVO.read_text()))
        novos = [link for link in atuais if link not in antigos]
        for i in range(0, len(novos), 10):
            linhas = [f"• {atuais[l]}\n{l}" for l in novos[i:i + 10]]
            avisar("🚨 Chegou na Tropical:\n\n" + "\n\n".join(linhas))
            time.sleep(3)

    ARQUIVO.write_text(json.dumps(sorted(atuais), indent=1))


if __name__ == "__main__":
    main()
