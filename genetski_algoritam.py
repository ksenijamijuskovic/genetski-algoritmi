"""Raspoređivanje ispita — Ksenija Mijušković, 25/026.
Model prema Čupiću (2010), str. 22–24, prilagođen istraživačkom radu.
Pokretanje: python genetski_algoritam.py
Dodatni eksperiment: python genetski_algoritam.py --eksperiment
"""
import argparse
import random
from itertools import combinations
from time import perf_counter
from statistics import mean

PREDMETI = (
    'Digitalna elektronika', 'Baze podataka', 'Strukture i algoritmi',
    'Filozofija nauke', 'Komunikacije i kultura govora'
)
# Redovi: S1–S7; kolone: C1–C5. Eksperimentalna matrica iz rada.
MATRICA = (
    (1, 1, 1, 1, 1),
    (1, 1, 1, 1, 1),
    (0, 1, 1, 0, 1),
    (1, 1, 1, 1, 1),
    (1, 1, 1, 1, 1),
    (0, 1, 1, 0, 1),
    (1, 1, 1, 0, 1),
)
DANI = ('Ponedjeljak', 'Utorak', 'Srijeda', 'Četvrtak', 'Petak')
VREMENA = ('08:00', '09:45', '11:45', '13:30', '15:00')
KAPACITET = 100
P1, P2 = 50, 5
VEL_POP, ITERACIJE = 50, 1000
PC, PM = 0.90, 0.05
BROJ_PREDMETA = len(PREDMETI)
TERMINA_DNEVNO = len(VREMENA)
BROJ_TERMINA = len(DANI) * TERMINA_DNEVNO


def dan(termin):
    """Redni broj dana (0–4) za termin označen brojem 1–25."""
    return (termin - 1) // TERMINA_DNEVNO


# Baze podataka (indeks 1) ne mogu se održavati petkom.
DOZVOLJENI = tuple(
    tuple(t for t in range(1, BROJ_TERMINA + 1)
          if i != 1 or dan(t) != 4)
    for i in range(BROJ_PREDMETA)
)
DOZVOLJENI_SKUP = tuple(frozenset(termini) for termini in DOZVOLJENI)
# Unaprijed pripremljeni alternativni termini ubrzavaju mutaciju.
ALTERNATIVE = tuple({t: tuple(u for u in termini if u != t) for t in termini}
                    for termini in DOZVOLJENI)
BROJ_STUDENATA = tuple(sum(red[i] for red in MATRICA)
                       for i in range(BROJ_PREDMETA))
# Svaki par predmeta računamo jednom, uz broj zajedničkih studenata.
PAROVI = tuple((i, j, broj) for i, j in combinations(range(BROJ_PREDMETA), 2)
               if (broj := sum(red[i] * red[j] for red in MATRICA)) > 0)


def evaluiraj(h):
    """Vrati kaznu validnog hromozoma ili None ako krši obavezni uslov."""
    if len(h) != BROJ_PREDMETA:
        return None
    popunjenost = [0] * (BROJ_TERMINA + 1)
    for i, t in enumerate(h):
        if t not in DOZVOLJENI_SKUP[i]:
            return None
        popunjenost[t] += BROJ_STUDENATA[i]
        if popunjenost[t] > KAPACITET:
            return None
    dani = [dan(t) for t in h]
    kazna = 0
    for i, j, zajednicki in PAROVI:
        if h[i] == h[j]:
            return None
        razmak = abs(dani[i] - dani[j])
        if razmak == 0:
            kazna += P1 * zajednicki
        elif razmak == 1:
            kazna += P2 * zajednicki
    return kazna


def pocetna_populacija(rng):
    """Nasumično generiši 50 izvodljivih rasporeda (sa njihovim kaznama)."""
    populacija = []
    for _ in range(VEL_POP):
        for _ in range(10000):
            h = [rng.choice(termini) for termini in DOZVOLJENI]
            kazna = evaluiraj(h)
            if kazna is not None:
                populacija.append((h, kazna))
                break
        else:
            raise RuntimeError('Nije pronađen izvodljiv početni raspored.')
    return populacija


def turnirska_selekcija(populacija, rng):
    """Dva najbolja od tri učesnika postaju roditelji; treći se mijenja."""
    indeksi = rng.sample(range(len(populacija)), 3)
    indeksi.sort(key=lambda i: populacija[i][1])
    return indeksi


def ukrstanje(r1, r2, rng):
    """Uniformno ukrštanje sa pc=0.90; inače kopiraj prvog roditelja."""
    if rng.random() >= PC:
        return r1.copy()
    return [a if rng.random() < 0.5 else b for a, b in zip(r1, r2)]


def mutacija(h, pm, rng):
    """Svaki gen nezavisno može dobiti novi dozvoljeni termin."""
    for i in range(len(h)):
        if rng.random() < pm:
            h[i] = rng.choice(ALTERNATIVE[i][h[i]])


def genetski_algoritam(pm=PM, seed=42):
    """Steady-state GA; u jednoj iteraciji nastaje najviše jedan potomak."""
    rng = random.Random(seed)
    populacija = pocetna_populacija(rng)
    najbolji, minimum = min(populacija, key=lambda x: x[1])
    najbolji = najbolji.copy()
    zbir = sum(k for _, k in populacija)
    istorija = [minimum]
    prosjeci = [zbir / VEL_POP]
    odbaceni = 0
    for _ in range(ITERACIJE):
        i, j, najlosiji = turnirska_selekcija(populacija, rng)
        potomak = ukrstanje(populacija[i][0], populacija[j][0], rng)
        mutacija(potomak, pm, rng)
        kazna = evaluiraj(potomak)
        if kazna is not None:
            zbir += kazna - populacija[najlosiji][1]
            populacija[najlosiji] = (potomak, kazna)
            if kazna < minimum:
                najbolji, minimum = potomak.copy(), kazna
        else:
            # Nevalidan potomak se odbacuje; populacija ostaje ista.
            odbaceni += 1
        istorija.append(minimum)
        prosjeci.append(zbir / VEL_POP)
    return najbolji, minimum, istorija, prosjeci, odbaceni


def ispisi_raspored(h):
    print(f"{'Dan':<15} {'Vrijeme':<8} {'Predmet':<32} Studenata")
    for i in sorted(range(BROJ_PREDMETA), key=lambda i: h[i]):
        t = h[i]
        print(f'{DANI[dan(t)]:<15} {VREMENA[(t-1)%TERMINA_DNEVNO]:<8} '
              f'{PREDMETI[i]:<32} {BROJ_STUDENATA[i]}')


def nacrtaj_grafikon(istorija, prosjeci):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.plot(istorija, label='Najbolja do tada pronađena kazna')
    ax.plot(prosjeci, label='Prosječna kazna populacije', alpha=0.8)
    ax.axhline(90, linestyle='--', label='Referentna kazna (90)')
    ax.set(xlabel='Iteracija', ylabel='Kazneni bodovi',
           title='Promjena kvaliteta rasporeda tokom optimizacije')
    ax.legend()
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig('napredak_algoritma.png', dpi=180)
    plt.close(fig)


def eksperiment():
    """Isti skup sjemena i svi ostali parametri za tri vrijednosti pm."""
    print('\nEksperiment: 30 nezavisnih pokretanja po vrijednosti mutacije')
    print('pm | min | prosjek | max | uspjeh (kazna 90)')
    for pm in (0.01, 0.05, 0.10):
        kazne = [genetski_algoritam(pm, seed)[1] for seed in range(30)]
        print(f'{pm:.2f} | {min(kazne)} | {mean(kazne):.2f} | {max(kazne)} | '
              f'{kazne.count(90)}/30')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--eksperiment', action='store_true')
    args = parser.parse_args()
    # Ručno formirani raspored iz rada (redosljed C1–C5).
    assert evaluiraj([19, 2, 11, 8, 25]) == 90
    pocetak = perf_counter()
    h, kazna, istorija, prosjeci, odbaceni = genetski_algoritam()
    trajanje = perf_counter() - pocetak
    assert evaluiraj(h) == kazna
    print('Najbolji hromozom:', h)
    ispisi_raspored(h)
    print('Najbolja početna kazna:', istorija[0])
    print('Konačna najbolja kazna:', kazna)
    print('Prva iteracija dostizanja konačne kazne:', istorija.index(kazna))
    print('Odbačeni nevalidni potomci:', odbaceni)
    print(f'Vrijeme optimizacije: {trajanje:.4f} s')
    nacrtaj_grafikon(istorija, prosjeci)
    if args.eksperiment:
        eksperiment()


if __name__ == '__main__':
    main()
