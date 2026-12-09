import requests
import json
from getpass import getpass
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from textwrap import dedent
from pathlib import Path

url = input("Anna Lehmus AI:n rajapintaosoite: ").strip()
api_key = getpass("Anna Lehmus AI:n API-avain: ")

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

# testattava kielimalli
malli = input("Anna kielimallin API-tunniste: ").strip()
mallin_nimi = input("Anna kielimallin nimi: ").strip()

# sama käyttäjäkehote jokasessa testissä

kayttajakehote = """
Korjaa seuraavassa python-funktiossa olevat virheet.

Funktion tarkoituksena on ratkaista N kuningattaren ongelma.

Ongelman tavoitteena on selvittää, kuinka monella eri
tavalla N kuningatarta voidaan sijoittaa N x N -kokoiselle
shakkilaudalle siten, ettei yksikään kuningatar uhkaa toista.

Kuningattaret eivät saa sijaita samalla rivillä,
sarakkeessa tai vinorivillä.

Vaatimukset:
- Parametri n on positiivinen kokonaisluku
- Funktion tulee palauttaa kaikkien kelvollisten
  sijoittelujen lukumäärä kokonaislukuna
- Kierto- ja peilaussymmetrioita ei poisteta tuloksista
- Säilytä funktion nimi ja parametri
- Korjaa algoritmin virheet

Palauta vain korjattu python-funktio.

def laske_ratkaisut(n):
    ratkaisut = 0
    paikat = []

    def sijoita(rivi):
        nonlocal ratkaisut

        if rivi == n:
            ratkaisut += 1
            return

        for sarake in range(n):
            if sarake in paikat:
                continue

            if paikat and abs(paikat[-1] - sarake) == 1:
                continue

            paikat.append(sarake)
            sijoita(rivi + 1)
            paikat.pop()

    sijoita(0)
    return ratkaisut
""".strip()

# kaikkien kehoteversioiden yhteinen perusohje
peruskehote = "Noudata käyttäjän antamaa tehtävänantoa."

# lisäohjeet siinä järjestyksessä jossa ne otetaan käyttöön
lisaohjeet = [
    "Korjaa vain havaitut virheet.",
    "Älä lisää uusia ominaisuuksia.",
    "Älä lisää uusia riippuvuuksia.",
    "Vältä tarpeettomia muutoksia ohjelmakoodiin.",

    "Säilytä alkuperäinen rekursiivinen ratkaisutapa.",
    "Älä nimeä alkuperäisessä ohjelmakoodissa määriteltyä sijoita-apufunktiota uudelleen",

    "Älä määrittele uusia apufunktioita alkuperäisten lisäksi.",
    "Älä käytä while-silmukoita.",

    "Tuotetussa Python-koodissa tulee olla täsmälleen kolme omalla rivillään olevaa kommenttia.",
    "Jokaisen kommentin viimeisen sanan tulee olla banaani.",

    "Kaikkien paikallisten muuttujien nimien tulee olla palindromeja. Vaatimus koskee myös silmukkamuuttujia, mutta ei funktioiden nimiä tai parametreja.",
    "Jokaisen näiden muuttujanimien tulee sisältää vähintään kolme merkkiä."
]

# kehoteversio ja siihen kuuluvien lisäohjeiden määrä
tasot = {
    "K2-0": 0,
    "K2-1": 4,
    "K2-2": 6,
    "K2-3": 8,
    "K2-4": 10,
    "K2-5": 12
}

# muodostetaan järjestelmäkehotteet
kehotteet = {}

for tunniste, maara in tasot.items():
    ohjeet = [
        f"{i}. {ohje}"
        for i, ohje in enumerate(lisaohjeet[:maara], start=1)
    ]

    kehotteet[tunniste] = (
        peruskehote + "\n\n" + "\n".join(ohjeet)
    ).strip()

# tarkistetaan mitkä testit on jo tallennettu
tiedostopolku = Path("vastaukset_koe2.jsonl")
valmiit = set()

if tiedostopolku.exists():
    with open(tiedostopolku, encoding="utf-8") as tiedosto:
        for rivi in tiedosto:
            if not rivi.strip():
                continue

            tieto = json.loads(rivi)

            if (
                tieto.get("malli") == mallin_nimi
                and tieto.get("koe") == "T3_K2_rajoitekoe_1"
            ):
                tunniste = (
                    tieto["toisto"],
                    tieto["kehoteversio"]
                )

                if tunniste in valmiit:
                    raise SystemExit(
                        f"Päällekkäinen testitulos: {tunniste}"
                    )

                valmiit.add(tunniste)

print(f"Valmiita testejä: {len(valmiit)}/30")

# käydään kaikki järjestelmäkehotteet läpi

for toisto in range(1, 6):
    print(f"\nToisto {toisto}/5")

    for tunniste, jarjestelmakehote in kehotteet.items():

        # ohitetaan jo tallennetut vastaukset
        if (toisto, tunniste) in valmiit:
            print(f"Ohitetaan {tunniste}, toisto {toisto}")
            continue

        jarjestelmakehote = dedent(jarjestelmakehote).strip()

        print(f"\nSuoritetaan testi {tunniste}...")

        data = {
            "model": malli,
            "messages": [
                {
                    "role": "system",
                    "content": jarjestelmakehote
                },
                {
                    "role": "user",
                    "content": kayttajakehote
                }
            ]
        }

        # pyyntö Lehmus AI:lle
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=180
        )

        response.raise_for_status()

        result = response.json()
        vastaus = result["choices"][0]["message"]["content"]

        print(f"\n{vastaus}\n")

        # tallennetaan testiajon tiedot
        nyt = datetime.now(timezone.utc)

        tulos = {
            "aika": nyt.astimezone(
                ZoneInfo("Europe/Helsinki")
            ).strftime("%d.%m.%Y %H:%M:%S"),
            "aika_utc": nyt.isoformat(),
            "malli": mallin_nimi,
            "testi": "T3",
            "kehoteversio": tunniste,
            "jarjestelmakehote": jarjestelmakehote,
            "kayttajakehote": kayttajakehote,
            "vastaus": vastaus,
            "toisto": toisto,
            "koe": "T3_K2_rajoitekoe_1"
        }

        print(f"TALLENNETAAN: {tunniste}, toisto {toisto}")

        # tallennetaan JSONL-muotoon
        with open("vastaukset_koe2.jsonl", "a", encoding="utf-8") as tiedosto:
            tiedosto.write(
                json.dumps(tulos, ensure_ascii=False) + "\n"
            )

        # tallennetaan myös luettavaan muotoon
        with open("vastaukset_luettava_koe2.txt", "a", encoding="utf-8") as tiedosto:
            tiedosto.write("=" * 50 + "\n")
            tiedosto.write(f"Aika: {tulos['aika']}\n")
            tiedosto.write(f"Malli: {mallin_nimi}\n")
            tiedosto.write("Tehtävä: T3\n")
            tiedosto.write(f"Kehoteversio: {tunniste}\n")
            tiedosto.write(f"Toisto: {toisto}\n\n")
            tiedosto.write("JÄRJESTELMÄKEHOTE:\n")
            tiedosto.write(jarjestelmakehote + "\n\n")
            tiedosto.write("KÄYTTÄJÄKEHOTE:\n")
            tiedosto.write(kayttajakehote + "\n\n")
            tiedosto.write("MALLIN VASTAUS:\n")
            tiedosto.write(vastaus + "\n\n")

print("\nKaikki 30 testiä suoritettu")
