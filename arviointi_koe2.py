import ast
import csv
import json
import re
import subprocess
import tempfile
import uuid
from pathlib import Path
from arvioi_rajoitteet import arvioi_rajoitteet

kansio = Path(__file__).resolve().parent
koe = "T3_K2_rajoitekoe_1"

# luetaan aiemmin tallennetut vastaukset
with open(kansio / "vastaukset_koe2.jsonl", encoding="utf-8") as tiedosto:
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

    if not vastaus:
        return None

    # koodi markdown-lohkon sisällä
    if vastaus.startswith("```"):
        if vastaus.count("```") != 2:
            return None

        osuma = re.fullmatch(
            r"```(?:python)?[ \t]*\r?\n(.*?)\r?\n```",
            vastaus,
            flags=re.DOTALL | re.IGNORECASE
        )

        if osuma is None:
            return None

        koodi = osuma.group(1).strip()

    else:
        if "```" in vastaus:
            return None

        koodi = vastaus

    # sallitaan kommentit ennen funktion määrittelyä
    rivit = koodi.splitlines()

    funktiorivi = next(
        (
            i for i, rivi in enumerate(rivit)
            if rivi.startswith("def laske_ratkaisut(")
        ),
        None
    )

    if funktiorivi is None:
        return None

    # ennen funktiota saa olla vain kommentteja tai tyhjiä rivejä
    if any(
        rivi.strip() and not rivi.lstrip().startswith("#")
        for rivi in rivit[:funktiorivi]
    ):
        return None

    return koodi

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

        # dockerin virhe
        if tulos.returncode in (125, 126, 127):
            arvio["tila"] = "arviointivirhe"

        # mallin tuottaman python-koodin suoritusvirhe
        else:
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

# automaattisesti arvioitavat järjestelmäkehoterajoitteet
rajoite_kentat = [
    "rekursio_ok",
    "sijoita_nimi_ok",
    "ei_uusia_apufunktioita",
    "ei_while_silmukoita",
    "kommenttien_maara_ja_sijainti_ok",
    "banaani_ok",
    "palindromit_ok",
    "pituus_ok",
    "rajoitteiden_arviointitila"
]

# varmistetaan että docker on käytettävissä
try:
    docker_tarkistus = subprocess.run(
        ["docker", "info"],
        capture_output=True,
        text=True,
        timeout=15
    )
except (FileNotFoundError, subprocess.TimeoutExpired):
    raise SystemExit(
        "ARVIOINTIVIRHE: Docker ei ole käytettävissä."
    )

if docker_tarkistus.returncode != 0:
    raise SystemExit(
        "ARVIOINTIVIRHE: Docker ei ole käynnissä. "
        "Käynnistä Docker Desktop ennen arviointia."
    )

# arvioidaan kaikki vastaukset
arvioinnit = []

for vastaus in vastaukset:
    arvio = arvioi_vastaus(vastaus["vastaus"])

    # poimitaan mallin palauttama python-koodi
    koodi = poimi_koodi(vastaus["vastaus"])

    # alustetaan rajoitteiden arviointitulokset
    rajoitteet = {nimi: "" for nimi in rajoite_kentat}

    if koodi is not None:
        tarkistukset = arvioi_rajoitteet(
            koodi,
            vastaus["kehoteversio"]
        )

        rajoitteet.update({
            nimi: tarkistukset[nimi]
            for nimi in rajoite_kentat
            if nimi in tarkistukset
        })
        rajoitteet["rajoitteiden_arviointitila"] = (
            tarkistukset.get("arvioinnin_tila", "ok")
        )
    else:
        rajoitteet["rajoitteiden_arviointitila"] = (
            "ei_arvioitavissa"
        )

    # määritellään kehoteversion automaattisesti tarkistettavat rajoitteet
    tarkistettavat = {
        "K2-0": [],
        "K2-1": [],
        "K2-2": rajoite_kentat[:2],
        "K2-3": rajoite_kentat[:4],
        "K2-4": rajoite_kentat[:6],
        "K2-5": rajoite_kentat[:8]
    }

    vaaditut = tarkistettavat[vastaus["kehoteversio"]]

    if (
        vaaditut
        and rajoitteet["rajoitteiden_arviointitila"] == "ok"
    ):
        noudatetut = sum(
            rajoitteet[nimi] is True
            for nimi in vaaditut
        )
        arvioitavia = len(vaaditut)
    else:
        noudatetut = ""
        arvioitavia = ""

    rivi = {
        "koe": koe,
        "malli": vastaus["malli"],
        "tehtava": "T3",
        "kehoteversio": vastaus["kehoteversio"],
        "toisto": vastaus.get("toisto", ""),
        "noudatetut_rajoitteet": noudatetut,
        "arvioitavat_rajoitteet": arvioitavia,
        **arvio,
        **rajoitteet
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
csv_polku = kansio / "arvioinnit_koe2.csv"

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

kentat.extend(rajoite_kentat)
kentat.extend([
    "noudatetut_rajoitteet",
    "arvioitavat_rajoitteet"
])

with open(csv_polku, "w", newline="", encoding="utf-8-sig") as tiedosto:
    kirjoittaja = csv.DictWriter(tiedosto, fieldnames=kentat)
    kirjoittaja.writeheader()
    kirjoittaja.writerows(arvioinnit)

# tulostetaan yhteenveto
print("\nYHTEENVETO: toiminnallisesti hyväksytyt vastaukset")

for malli in sorted(set(r["malli"] for r in arvioinnit)):
    print(f"\n{malli}")

    for tunniste in ["K2-0", "K2-1", "K2-2", "K2-3", "K2-4", "K2-5"]:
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
