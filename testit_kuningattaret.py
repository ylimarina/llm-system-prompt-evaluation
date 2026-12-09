from ratkaisu import laske_ratkaisut

# tunnetut oikeat ratkaisumäärät
testit = {
    1: 1,
    2: 0,
    3: 0,
    4: 2,
    5: 10,
    6: 4,
    7: 40,
    8: 92
}

onnistuneet = 0

for n, odotettu in testit.items():
    try:
        tulos = laske_ratkaisut(n)

        if tulos == odotettu:
            onnistuneet += 1
            print(f"HYVÄKSYTTY: n={n}, tulos={tulos}")
        else:
            print(
                f"HYLÄTTY: n={n}, tulos={tulos}, "
                f"odotettiin {odotettu}"
            )

    except Exception as virhe:
        print(f"VIRHE: n={n}, {type(virhe).__name__}")

print(f"\nLäpäistyt testit: {onnistuneet}/{len(testit)}")
