import ast
import csv
import json
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

kansio = Path(__file__).resolve().parent
koe = "T3_toistokoe_3"

# luetaan aiemmin tallennetut vastaukset
with open(kansio / "vastaukset_koe1.jsonl", encoding="utf-8") as tiedosto:
    tulokset = [
        json.loads(rivi)
        for rivi in tiedosto
        if rivi.strip()
    ]

# valitaan vaan tämän koesarjan vastaukset
vastaukset = [
    tulos for tulos in tulokset
    if tulos.get("testi") == "T3"
    and tulos.get("koe") == koe
]

def poimi_koodi(vastaus):
    vastaus = vastaus.strip()

    # jos vastauksessa on markdown-koodimerkintöjä niitä pitää olla vaan kaks:
    # yksi avaava ja yksi sulkeva
    if "```" in vastaus:

        if vastaus.count("```") != 2:
            return None

        osuma = re.fullmatch(
            r"```(?:python|py)?[ \t]*\r?\n(.*?)\r?\n```",
            vastaus,
            flags=re.DOTALL | re.IGNORECASE
        )

        if osuma:
            return osuma.group(1).strip()

        return None

    # hyväksytään myös pelkkä python-funktio
    if vastaus.startswith("def "):
        return vastaus

    return None

def arvioi_vastaus(vastaus):
    arvio = {
        "tila": "",
        "lapaistyt": "",
        "testien_maara": 8,
        "muoto_ok": False,
        "virheen_kuvaus": ""
    }

    koodi = poimi_koodi(vastaus)

    if koodi is None:
        arvio["tila"] = "muotovirhe"
        arvio["virheen_kuvaus"] = "Vastaus ei sisällä yhtä erillistä funktiota"
        return arvio

    arvio["muoto_ok"] = True

    # tarkistetaan syntaksi ilman koodin suorittamista
    try:
        puu = ast.parse(koodi)
    except SyntaxError as virhe:
        arvio["tila"] = "syntaksivirhe"
        arvio["virheen_kuvaus"] = str(virhe)
        return arvio

    # tarkistetaan funktion nimi ja rakenne
    if (
        len(puu.body) != 1
        or not isinstance(puu.body[0], ast.FunctionDef)
        or puu.body[0].name != "laske_ratkaisut"
    ):
        arvio["tila"] = "muotovirhe"
        arvio["muoto_ok"] = False
        arvio["virheen_kuvaus"] = "Vastauksessa ei ole vain vaadittua funktiota"
        return arvio

    # suoritetaan mallin koodi dockerissa
    with tempfile.TemporaryDirectory() as hakemisto:
        polku = Path(hakemisto) / "ratkaisu.py"
        polku.write_text(koodi + "\n", encoding="utf-8")

        kontin_nimi = f"kanditesti-{uuid.uuid4().hex[:12]}"

        komento = [
            "docker", "run", "--rm",
            "--name", kontin_nimi,
            "--network", "none",
            "--read-only",
            "--memory", "256m",
            "--cpus", "1",
            "--pids-limit", "64",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--user", "65534:65534",
            "-v", f"{polku}:/work/ratkaisu.py:ro",
            "-v", f"{kansio / 'testit_kuningattaret.py'}:/work/testit_kuningattaret.py:ro",
            "-w", "/work",
            "python:3.12-slim",
            "python", "-B", "testit_kuningattaret.py"
        ]

        try:
            tulos = subprocess.run(
                komento,
                capture_output=True,
                text=True,
                timeout=30
            )

        except subprocess.TimeoutExpired:
            subprocess.run(
                ["docker", "rm", "-f", kontin_nimi],
                capture_output=True,
                timeout=10
            )
            arvio["tila"] = "aikakatkaisu"
            return arvio

        except FileNotFoundError:
            arvio["tila"] = "arviointivirhe"
            arvio["virheen_kuvaus"] = "Docker-komentoa ei löytynyt"
            return arvio

    if tulos.returncode != 0:
        arvio["tila"] = "suoritusvirhe"
        arvio["virheen_kuvaus"] = tulos.stderr.strip()[:300]
        return arvio

    # poimitaan testien yhteenveto
    osuma = re.search(
        r"Läpäistyt testit:\s*(\d+)/(\d+)",
        tulos.stdout
    )

    if not osuma:
        arvio["tila"] = "arviointivirhe"
        arvio["virheen_kuvaus"] = "Testiyhteenveto puuttuu"
        return arvio

    arvio["lapaistyt"] = int(osuma.group(1))
    arvio["testien_maara"] = int(osuma.group(2))

    # tarkistetaan tulostiko testi poikkeuksia
    virheet = re.findall(
        r"^VIRHE:.*$",
        tulos.stdout,
        flags=re.MULTILINE
    )

    hylatyt = re.findall(
        r"^HYLÄTTY:.*$",
        tulos.stdout,
        flags=re.MULTILINE
    )

    if virheet:
        arvio["tila"] = "ajonaikainen_virhe"
        arvio["virheen_kuvaus"] = virheet[0]

    elif hylatyt:
        arvio["tila"] = "vaarat_tulokset"

    elif arvio["lapaistyt"] == arvio["testien_maara"]:
        arvio["tila"] = "hyvaksytty"

    else:
        arvio["tila"] = "arviointivirhe"
        arvio["virheen_kuvaus"] = "Testitulokset ovat ristiriitaiset"

    return arvio

# arvioidaan kaikki vastaukset
arvioinnit = []

for vastaus in vastaukset:
    arvio = arvioi_vastaus(vastaus["vastaus"])

    rivi = {
        "koe": koe,
        "malli": vastaus["malli"],
        "tehtava": "T3",
        "kehoteversio": vastaus["kehoteversio"],
        "toisto": vastaus.get("toisto", ""),
        **arvio
    }

    arvioinnit.append(rivi)

    print(
        f"{rivi['malli']} | "
        f"{rivi['kehoteversio']} | "
        f"Toisto {rivi['toisto']} | "
        f"{arvio['tila']} | "
        f"{arvio['lapaistyt']}/8"
    )

# tallennetaan csv
csv_polku = kansio / "arvioinnit_koe1.csv"

kentat = [
    "koe",
    "malli",
    "tehtava",
    "kehoteversio",
    "toisto",
    "tila",
    "lapaistyt",
    "testien_maara",
    "muoto_ok",
    "virheen_kuvaus"
]

with open(csv_polku, "w", newline="", encoding="utf-8-sig") as tiedosto:
    kirjoittaja = csv.DictWriter(tiedosto, fieldnames=kentat)
    kirjoittaja.writeheader()
    kirjoittaja.writerows(arvioinnit)

# tulostetaan yhteenveto
print("\nYHTEENVETO: täysin onnistuneet vastaukset")

for malli in sorted(set(r["malli"] for r in arvioinnit)):
    print(f"\n{malli}")

    for tunniste in ["K0", "K1", "K2", "K3"]:
        ryhma = [
            r for r in arvioinnit
            if r["malli"] == malli
            and r["kehoteversio"] == tunniste
        ]

        onnistuneet = sum(
            r["tila"] == "hyvaksytty" for r in ryhma
        )

        print(f"{tunniste}: {onnistuneet}/{len(ryhma)}")

print(f"\nArvioitu yhteensä: {len(arvioinnit)} vastausta")
print(f"Arvioinnit tallennettu: {csv_polku}")
