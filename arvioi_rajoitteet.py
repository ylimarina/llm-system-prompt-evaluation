import ast
import io
import tokenize

# kommenttirajoitteiden tarkistus
def tarkista_kommentit(koodi, erittely=False):
    rivit = koodi.splitlines()

    # etsitään kaikki python-kommentit
    kommentit = [
        osa
        for osa in tokenize.generate_tokens(
            io.StringIO(koodi).readline
        )
        if osa.type == tokenize.COMMENT
    ]

    # kommentteja pitää olla tismalleen kolme
    maara_ok = len(kommentit) == 3

    # jokaisen kommentin pitää olla omalla rivillään
    omat_rivit_ok = all(
        rivit[osa.start[0] - 1][:osa.start[1]].strip() == ""
        for osa in kommentit
    )

    # jokaisen kommentin viimeinen sana pitää olla banaani
    banaani_ok = bool(kommentit) and all(
        osa.string[1:].strip().split()[-1] == "banaani"
        if osa.string[1:].strip() else False
        for osa in kommentit
    )

    tulokset = {
        "kommenttien_maara_ja_sijainti_ok": maara_ok and omat_rivit_ok,
        "banaani_ok": banaani_ok
    }

    if erittely:
        return tulokset

    return all(tulokset.values())

# paikallisten muuttujien nimien tarkistus
def tarkista_muuttujat(koodi):
    puu = ast.parse(koodi)

    # etsitään laske_ratkaisut-funktio
    funktio = next(
        (
            solmu for solmu in puu.body
            if isinstance(solmu, ast.FunctionDef)
            and solmu.name == "laske_ratkaisut"
        ),
        None
    )

    if funktio is None:
        return None

    # kerätään pääfunktion ja sisäkkäisten funktioiden
    # parametrien nimet, joita rajoite ei koske
    parametrit = {
        solmu.arg
        for solmu in ast.walk(funktio)
        if isinstance(solmu, ast.arg)
    }

    # poimitaan paikalliset muuttujat ja silmukkamuuttujat
    # mutta jätetään parametrien nimet pois
    nimet = {
        solmu.id
        for solmu in ast.walk(funktio)
        if isinstance(solmu, ast.Name)
        and isinstance(solmu.ctx, ast.Store)
        and solmu.id not in parametrit
    }

    # tarkistetaan ovatko nimet palindromeja
    palindromit_ok = all(
        nimi == nimi[::-1]
        for nimi in nimet
    )

    # tarkistetaan vähintään kolmen merkin pituus
    pituus_ok = all(
        len(nimi) >= 3
        for nimi in nimet
    )

    return {
        "muuttujat": sorted(nimet),
        "palindromit_ok": palindromit_ok,
        "pituus_ok": pituus_ok
    }

# ohjelmakoodin rakenteellisten rajoitteiden tarkistus
def tarkista_rakenne(koodi):
    puu = ast.parse(koodi)

    # etsitään alkuperäinen pääfunktio
    paa = next(
        (
            solmu for solmu in puu.body
            if isinstance(solmu, ast.FunctionDef)
            and solmu.name == "laske_ratkaisut"
        ),
        None
    )

    if paa is None:
        return None

    # etsitään alkuperäinen sijoita-apufunktio
    sijoita = next(
        (
            solmu for solmu in paa.body
            if isinstance(solmu, ast.FunctionDef)
            and solmu.name == "sijoita"
        ),
        None
    )

    # lasketaan kaikki määritellyt funktiot
    funktiot = [
        solmu for solmu in ast.walk(puu)
        if isinstance(
            solmu,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        )
    ]

    # tarkistetaan kutsuuko sijoita itseään
    rekursio_ok = (
        sijoita is not None
        and any(
            isinstance(solmu, ast.Call)
            and isinstance(solmu.func, ast.Name)
            and solmu.func.id == "sijoita"
            for solmu in ast.walk(sijoita)
        )
    )

    # tarkistetaan rakenteelliset rajoitteet
    return {
        "rekursio_ok": rekursio_ok,
        "sijoita_nimi_ok": sijoita is not None,
        "ei_uusia_apufunktioita": len(funktiot) <= 2,
        "ei_while_silmukoita": not any(
            isinstance(solmu, ast.While)
            for solmu in ast.walk(puu)
        )
    }

# yhdistetään tarkistukset kehoteversion perusteella
def arvioi_rajoitteet(koodi, kehoteversio):

    # tarkistetaan python-koodin syntaksi
    try:
        puu = ast.parse(koodi)
    except SyntaxError:
        return {"arvioinnin_tila": "syntaksivirhe"}

    # tarkistetaan että pääfunktio löytyy
    paa_funktio = any(
        isinstance(solmu, ast.FunctionDef)
        and solmu.name == "laske_ratkaisut"
        for solmu in puu.body
    )

    if not paa_funktio:
        return {"arvioinnin_tila": "paa_funktio_puuttuu"}

    taso = int(kehoteversio.split("-")[-1])
    tulokset = {}

    # K2-2: rekursio ja apufunktion nimi
    if taso >= 2:
        rakenne = tarkista_rakenne(koodi)

        tulokset["rekursio_ok"] = rakenne["rekursio_ok"]
        tulokset["sijoita_nimi_ok"] = rakenne["sijoita_nimi_ok"]

    # K2-3: muut rakenteelliset rajoitteet
    if taso >= 3:
        tulokset["ei_uusia_apufunktioita"] = (
            rakenne["ei_uusia_apufunktioita"]
        )
        tulokset["ei_while_silmukoita"] = (
            rakenne["ei_while_silmukoita"]
        )

    # K2-4: kommenttirajoitteet
    if taso >= 4:
        tulokset.update(
            tarkista_kommentit(koodi, erittely=True)
        )

    # K2-5: muuttujanimien rajoitteet
    if taso >= 5:
        muuttujat = tarkista_muuttujat(koodi)

        tulokset["palindromit_ok"] = (
            muuttujat["palindromit_ok"]
        )
        tulokset["pituus_ok"] = (
            muuttujat["pituus_ok"]
        )

    return tulokset
