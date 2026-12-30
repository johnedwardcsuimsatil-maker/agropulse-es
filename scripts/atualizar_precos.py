import json
import re
from datetime import datetime, timezone, timedelta
from urllib.request import Request, urlopen

URL_COOABRIEL = "https://www.cooabriel.coop.br/"
ARQUIVO_SAIDA = "precos.json"


def ler_json_atual():
    try:
        with open(ARQUIVO_SAIDA, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "ultima_atualizacao": "",
            "fonte": "Cooabriel",
            "conilon_es_saca": 808.00,
            "pimenta_es_kg": 24.88,
            "pimenta_es_saca_60kg": 1492.80,
            "observacao": "Base inicial."
        }


def limpar_valor(texto):
    return float(texto.replace(".", "").replace(",", "."))


def main():
    dados = ler_json_atual()
    fuso_br = timezone(timedelta(hours=-3))
    agora = datetime.now(fuso_br).isoformat(timespec="seconds")

    try:
        req = Request(
            URL_COOABRIEL,
            headers={"User-Agent": "Mozilla/5.0 (AgroPulse-ES Bot)"}
        )
        with urlopen(req, timeout=20) as resp:
            html = resp.read().decode("utf-8", errors="ignore")

        texto = re.sub(r"<[^>]+>", " ", html)
        texto = re.sub(r"\s+", " ", texto)

        match_conilon = re.search(r"Conilon.{0,80}?R\$\s*([\d\.]+,\d{2})", texto, re.IGNORECASE)
        match_pimenta = re.search(r"Pimenta.{0,80}?R\$\s*([\d\.]+,\d{2})", texto, re.IGNORECASE)

        atualizou = False

        if match_conilon:
            valor_conilon = limpar_valor(match_conilon.group(1))
            if 300 <= valor_conilon <= 3000:
                dados["conilon_es_saca"] = round(valor_conilon, 2)
                atualizou = True

        if match_pimenta:
            valor_pimenta = limpar_valor(match_pimenta.group(1))
            if 5 <= valor_pimenta <= 200:
                dados["pimenta_es_kg"] = round(valor_pimenta, 2)
                dados["pimenta_es_saca_60kg"] = round(valor_pimenta * 60, 2)
                atualizou = True

        dados["ultima_atualizacao"] = agora
        dados["fonte"] = "Cooabriel"
        dados["observacao"] = (
            "Atualizado automaticamente via site da Cooabriel."
            if atualizou
            else "Página acessada, mas nenhum valor novo foi encontrado no padrão esperado; mantida a última cotação."
        )

    except Exception as e:
        dados["ultima_atualizacao"] = agora
        dados["observacao"] = f"Falha temporária ao acessar a Cooabriel ({type(e).__name__}); mantida a última cotação."

    with open(ARQUIVO_SAIDA, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)

    print("Finalizado:", dados["observacao"])


if __name__ == "__main__":
    main()
