# -*- coding: utf-8 -*-
"""Porovnani kkse12.csv (konvencni PH) s PDF top-red-byku-podle-sih-konvencni-ph.pdf.

Porovnava spolecne sloupce pro kazde zvire (parovani pres UZ / CISLO-BYKA)
a kontroluje shodu poradi zvirat v obou souborech.
"""
import csv
import re
import pdfplumber

CSV_FILE = "kkse12.csv"
PDF_FILE = "top-red-byku-podle-sih-konvencni-ph.pdf"

# mapovani: sloupec v PDF -> sloupec v CSV
COLMAP = [
    ("Poradi", "POR"),
    ("Jmeno", "KOD JMENO"),
    ("UZ", "CISLO-BYKA"),
    ("Linie a registr", "LIN-REG"),
    ("Rok narozeni", "NAR"),
    ("Jmeno otce", "OTEC JM"),
    ("Jmeno otce matky", "OM JM"),
    ("SIH", "SIH"),
    ("Pocet dcer", "CZ-DCM"),
    ("Pocet staji", "CZ-STM"),
    ("R Prod", "SPOL M"),
    ("DSI MLK", "DSI-MLK"),
    ("PH Mleko kg", "MLK"),
    ("PH Tuk %", "T %"),
    ("PH Tuk kg", "TKG"),
    ("PH Bilkovina %", "B %"),
    ("PH Bilkovina kg", "BKG"),
    ("RPH SB", "SB"),
    ("Pocet dcer EXT", "CZ-DCE"),
    ("Pocet staji EXT", "CZ-STE"),
    ("R Ext", "SPOL E"),
    ("RPH KON", "KON"),
    ("RPH VEM", "VEM"),
    ("RPH Celkem", "EXT"),
    ("RPH Plod Dcer", "PLD"),
    ("DSI DLH", "DSI-DLV"),
    ("Kod organizace", "ORG"),
]


def norm(val):
    """Normalizace hodnoty: zalomeni radku, vicenasobne mezery, cisla."""
    if val is None:
        return ""
    s = val.replace("\n", " ").strip()
    s = re.sub(r"\s+", " ", s)
    # ciselna hodnota: odstranit mezery (oddelovac tisicu), carku na tecku
    num = s.replace(" ", "").replace(",", ".")
    if re.fullmatch(r"-?\d+(\.\d+)?", num):
        f = float(num)
        return str(int(f)) if f == int(f) else ("%g" % f)
    return s


def load_csv():
    rows = []
    with open(CSV_FILE, encoding="cp1250") as f:
        reader = csv.reader(f, delimiter=";")
        header = [h.strip() for h in next(reader)]
        for r in reader:
            if not any(c.strip() for c in r):
                continue
            rows.append({header[i]: r[i].strip() for i in range(len(header))})
    return rows


def load_pdf():
    rows = []
    with pdfplumber.open(PDF_FILE) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for r in table:
                    first = (r[0] or "").strip()
                    if not first or not first.isdigit():
                        continue  # hlavicka
                    rows.append(r)
    return rows


def main():
    csv_rows = load_csv()
    pdf_rows = load_pdf()
    print("Pocet zvirat v CSV: %d, v PDF: %d" % (len(csv_rows), len(pdf_rows)))

    # 1) kontrola poradi podle UZ
    csv_uz = [r["CISLO-BYKA"].strip() for r in csv_rows]
    pdf_uz = [norm(r[2]).replace(" ", "") for r in pdf_rows]
    if csv_uz == pdf_uz:
        print("PORADI: shodne - zvirata jdou v obou souborech ve stejnem poradi.")
    else:
        print("PORADI: ROZDILNE!")
        only_csv = [u for u in csv_uz if u not in pdf_uz]
        only_pdf = [u for u in pdf_uz if u not in csv_uz]
        if only_csv:
            print("  Jen v CSV:", only_csv)
        if only_pdf:
            print("  Jen v PDF:", only_pdf)
        for i, (a, b) in enumerate(zip(csv_uz, pdf_uz), 1):
            if a != b:
                print("  radek %d: CSV=%s  PDF=%s" % (i, a, b))

    # 2) porovnani sloupcu po zvireti (parovani pres UZ)
    pdf_by_uz = {u: r for u, r in zip(pdf_uz, pdf_rows)}
    diff_count = 0
    print("\nROZDILY VE SLOUPCICH:")
    for crow in csv_rows:
        uz = crow["CISLO-BYKA"].strip()
        prow = pdf_by_uz.get(uz)
        if prow is None:
            print("  %s (%s): v PDF chybi!" % (crow["KOD JMENO"], uz))
            diff_count += 1
            continue
        diffs = []
        for i, (pdf_name, csv_name) in enumerate(COLMAP):
            pv = norm(prow[i])
            cv = norm(crow[csv_name])
            if pdf_name == "UZ":
                pv = pv.replace(" ", "")
            if pv != cv:
                diffs.append("%s (CSV '%s'): CSV=%s | PDF=%s" % (pdf_name, csv_name, cv, pv))
        if diffs:
            diff_count += 1
            print("  %s (%s):" % (crow["KOD JMENO"], uz))
            for d in diffs:
                print("    - " + d)
    if diff_count == 0:
        print("  Zadne rozdily - vsechny spolecne sloupce se u vsech zvirat shoduji.")
    else:
        print("\nCelkem zvirat s rozdily: %d" % diff_count)

    # sloupce CSV, ktere v PDF nejsou
    extra = [c for c in csv_rows[0] if c not in {m[1] for m in COLMAP} and c]
    print("\nSloupce CSV bez protejsku v PDF (neporovnavano):", ", ".join(extra))


if __name__ == "__main__":
    main()
