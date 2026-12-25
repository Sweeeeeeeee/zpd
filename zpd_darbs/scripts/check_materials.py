"""Pirms nodošanas pārbauda salikto failu formātu, lappuses un runātāja piezīmes."""

import os
import json
from math import isclose
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
PPT = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
DRAWING = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
CHART = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"


def output(*args):
    return subprocess.check_output(args, text=True, env={**os.environ, "LC_ALL": "C"})


def page_count(pdf, size=None):
    info = output("pdfinfo", str(pdf))
    if size:
        dimensions = re.search(r"^Page size:\s+([.\d]+) x ([.\d]+) pts", info, re.M)
        if not dimensions or any(abs(float(pt) * 25.4 / 72 - mm) > 1
                                 for pt, mm in zip(dimensions.groups(), size)):
            raise ValueError(f"{pdf.name}: gaidītais izmērs ir {size[0]} × {size[1]} mm")
    return int(re.search(r"^Pages:\s+(\d+)", info, re.M)[1])


def slide_count(path):
    with ZipFile(path) as slides:
        presentation = ET.fromstring(slides.read("ppt/presentation.xml"))
        return len(presentation.findall(f"{PPT}sldIdLst/{PPT}sldId"))


def check_paper(paper):
    pages = page_count(paper, (210, 297))
    text = output("pdftotext", "-layout", str(paper), "-").split("\f")[:pages]
    appendix = next((i for i, page in enumerate(text)
                     if re.match(r"^\s*(?:1\.\s+pielikums|Appendix 1)\s*\n", page, re.I)), pages)
    if appendix > 16 or (pages - appendix) * 3 > pages:
        raise ValueError(f"{paper.name}: {appendix} pamata lpp., {pages - appendix} pielikumu lpp.")
    if pages < 2 or not all(word in text[1] for word in ("Anotācija", "Abstract")):
        raise ValueError("Aiz titullapas jābūt abām anotācijām vienā lapā.")
    fonts = output("pdffonts", "-f", "1", "-l", "2", str(paper)).splitlines()[2:]
    if not fonts or any("TimesNewRoman" not in row.split()[0] or row.split()[-5] != "yes"
                        for row in fonts):
        raise ValueError("Titullapai un anotācijām vajadzīgs iegults Times New Roman fonts.")

    return pages


class StagePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.slides = []
        self.files = []
        self.trace = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "section" and "slide" in attributes.get("class", "").split():
            self.slides.append(attributes["id"])
        if tag in {"img", "script"} and "src" in attributes:
            self.files.append(attributes["src"])
        if tag == "link" and attributes.get("rel") == "stylesheet":
            self.files.append(attributes["href"])
        if attributes.get("id") == "rule-strip":
            self.trace = attributes


def check_stage(slide_count):
    folder = ROOT.parent / "docs/results/prezentacija"
    page = StagePage()
    page.feed((folder / "demo.html").read_text())
    if len(page.slides) != slide_count or len(set(page.slides)) != slide_count:
        raise ValueError("Pārlūka un PowerPoint slaidu secības garumi atšķiras.")
    if not all((folder / name).is_file() for name in page.files):
        raise ValueError("Pārlūka prezentācijā trūkst vietēja attēla, skripta vai stila.")
    item = page.trace
    records = ROOT.parent / "results/latvia-domains/completed" / (item["data-run"] + ".jsonl")
    row, = (r for r in map(json.loads, records.read_text().splitlines()) if r["name"] == item["data-record"])
    proof = row["proof"].split("# Proof:", 1)[1].split("# Appendix:", 1)[0]
    rules = re.findall(r"^\d+\.\s*\|.*?=\((r\d+|AR)\b", proof, re.M)
    if not rules or rules != item["data-rules"].split():
        raise ValueError("Demonstrācijas paņēmienu secība atšķiras no arhīvā saglabātajiem soļiem.")



def check_speaker_notes(deck, slides):
    with ZipFile(deck) as pptx:
        notes = [name for name in pptx.namelist()
                 if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", name)]
        if len(notes) != slides:
            raise ValueError("Kādam slaidam trūkst runātāja piezīmju.")
        for name in notes:
            shapes = ET.fromstring(pptx.read(name)).iter(PPT + "sp")
            body = [shape for shape in shapes if any(ph.get("type") == "body"
                    for ph in shape.iter(PPT + "ph"))]
            if not any((t.text or "").strip() for shape in body for t in shape.iter(DRAWING + "t")):
                raise ValueError(f"Tukšas runātāja piezīmes: {name}")

def check():
    pages = check_paper(ROOT / "arhivs/zpd.pdf")
    deck = ROOT / "arhivs/prezentacija.pptx"
    slides = slide_count(deck)
    if slides == 0 or page_count(deck.with_suffix(".pdf")) != slides:
        raise ValueError("PowerPoint slaidu un PDF lappušu skaits atšķiras.")
    check_stage(slides)
    check_speaker_notes(deck, slides)

    if page_count(ROOT / "arhivs/plakats.pdf", (841, 1189)) != 1:
        raise ValueError("A0 plakātam jābūt vienā lappusē.")
    drafts = ROOT / "arhivs/melnraksti"
    check_paper(drafts / "darbs.pdf")
    if not slide_count(drafts / "prezentacija.pptx"):
        raise ValueError("Neizdevās nolasīt darba vai slaidu melnrakstu.")
    editable_poster = ET.parse(drafts / "plakats.svg").getroot()
    if (editable_poster.get("width"), editable_poster.get("height")) != ("841mm", "1189mm"):
        raise ValueError("Plakāta melnrakstam jābūt A0 formātā.")
    print(f"Arhīvs: {pages} lpp.; prezentācija: {slides} slaidi ar piezīmēm; plakāts: A0. Melnraksti nolasīti.")


def reference_counts():
    result = ROOT.parent / "results/difficulty/dec17/windows-batch.json"
    measurements = json.loads(result.read_text())["coverage_across_checkpoints"]
    return [(measurements[key]["always_missed"], measurements[key]["rows"])
            for key in ("one", "two", "three_plus")]


def check_school_papers():
    studies = ROOT.parent / "results/difficulty/dec23"
    later = json.loads((studies.parent / "dec25/later-paired-results.json").read_text())
    small = next(row for row in later["comparisons"] if row["arms"] == ["small-m8-k6", "small-m8-k10"])
    tier = small["bands"]["multiple/zero"]
    multi = small["bands"]["multiple"]
    score = json.loads((studies / "imo-score-prediction.json").read_text())["summary"]
    transfer = json.loads((studies.parent / "dec25/imo-geometry.json").read_text())
    geometry = transfer["results"]["static_figures"]["leave_one_year_out"]["summary"]
    difficulty_markers = (
        "63", "132", "504", "3,3%", "26,2%", "47,0%", str(tier["rows"]),
        str(small["pairs"]), f"{100 * multi['delta']:.2f}",
        f"{100 * tier['left']:.2f}%", f"{100 * tier['right']:.2f}%",
        f"{score['position']['contestant_weighted_mae']:.2f}",
        f"{score['position_and_band']['contestant_weighted_mae']:.2f}",
        f"{geometry['position']['contestant_weighted_mae']:.2f}",
        f"{geometry['position_and_band']['contestant_weighted_mae']:.2f}",
    )
    for name, recovery_phrase in (
        ("zpd-review.pdf", "piecus Latvijas kopumus"),
        ("zpd-school-en.pdf", "five Latvian groups"),
    ):
        paper = ROOT / "darbs" / name
        pages = check_paper(paper)
        text = output("pdftotext", "-layout", str(paper), "-")
        first, abstract, *rest = text.split("\f")
        normalized = re.sub(r"\s+", "", text).replace(".", ",")
        if not all(value.replace(".", ",") in normalized for value in difficulty_markers):
            raise ValueError(f"{name}: PDF trūkst aktuāla grūtības rādītāja")
        without_line_hyphens = re.sub(r"(?<=\w)-[ \t]*\n[ \t]*(?=\w)", "", text)
        if recovery_phrase not in " ".join(without_line_hyphens.split()):
            raise ValueError(f"{name}: PDF trūkst soļu atgūšanas rezultāta")
        if not all(value in abstract for value in ("49", "132", "504", "18")):
            raise ValueError(f"{name}: anotācijās trūkst galveno skaitļu")
        if any("�" in page for page in [first, abstract, *rest]):
            raise ValueError(f"{name}: PDF nav nolasāma rakstzīme")
        print(f"{name}: {pages} lpp., A4, abas anotācijas un galvenie rezultāti")


def check_defense():
    fractions = reference_counts()
    studies = ROOT.parent / "results/difficulty"
    circle = json.loads((studies / "dec09-low-resource/summary.json").read_text())["primary_pairs"]
    recovery = json.loads((studies / "dec23/scanner-budget-analysis.json").read_text())["traceback_recovery"]
    comparison = []
    for cohort in ("latvian", "usamo"):
        row = json.loads((studies / f"dec19/{cohort}-policy-final-summary.json").read_text())
        n, counts = row["groups"], row["counts"]
        values = (n - counts["excluded"], counts["both"] + counts["loss"], counts["both"] + counts["gain"],
                  len(recovery["deduction"][cohort]["recovery_groups"]))
        comparison.append([f"{x}/{n}" for x in values])
    for language in ("lv", "en"):
        deck = ROOT / f"prezentacija/zpd-aizstavesana-{language}.pptx"
        poster = ROOT / f"plakats/zpd-plakats-{language}.svg"
        slides = slide_count(deck)
        if slides != 8 or page_count(deck.with_suffix(".pdf")) != slides:
            raise ValueError(f"{deck.name}: vajag 8 slaidus gan PPTX, gan PDF")
        check_speaker_notes(deck, slides)
        with ZipFile(deck) as package:
            charts = [name for name in package.namelist()
                      if re.fullmatch(r"ppt/(?:slides/)?charts/chart\d+\.xml", name)]
            if len(charts) != 1 or not any(name.endswith(".xlsx") for name in package.namelist()):
                raise ValueError(f"{deck.name}: grūtības diagrammai trūkst rediģējamo datu")
            chart = ET.fromstring(package.read(charts[0]))
            values = chart.findall(f".//{CHART}ser/{CHART}val//{CHART}pt/{CHART}v")
            if len(values) != len(fractions) or not all(
                isclose(float(value.text), n / total)
                for value, (n, total) in zip(values, fractions, strict=True)
            ):
                raise ValueError(f"{deck.name}: diagrammas dati atšķiras no mērījuma")
            for index, expected in ((4, [[str(circle[key])] for key in ("both", "circles_only", "full_only", "neither")]),
                                    (5, comparison)):
                table_slide = ET.fromstring(package.read(f"ppt/slides/slide{index}.xml"))
                table = table_slide.find(".//" + DRAWING + "tbl")
                if table is None:
                    raise ValueError(f"{deck.name}: trūkst rediģējamas rezultātu tabulas")
                rows = [[cell.findtext(".//" + DRAWING + "t") for cell in row.findall(DRAWING + "tc")[1:]]
                        for row in table.findall(DRAWING + "tr")[1:]]
                if rows != expected:
                    raise ValueError(f"{deck.name}: {index}. slaida tabula atšķiras no mērījuma")

        dimensions = ET.parse(poster).getroot().attrib
        if (dimensions["width"], dimensions["height"]) != ("841mm", "1189mm"):
            raise ValueError(f"{poster.name}: avotam jābūt A0 formātā")
        poster_pdf = poster.with_suffix(".pdf")
        if page_count(poster_pdf, (841, 1189)) != 1:
            raise ValueError(f"{poster_pdf.name}: gaidāma viena lapa")
        poster_text = output("pdftotext", "-layout", str(poster_pdf), "-")
        markers = [f"{n}/{total}" for n, total in fractions] + ["18"] + [x for row in comparison for x in row]
        if any(marker not in poster_text.replace(" ", "") for marker in markers):
            raise ValueError(f"{poster_pdf.name}: nevar nolasīt galvenos rezultātus")
        print(f"{language}: 8 slaidi ar piezīmēm, divas rediģējamas tabulas un diagramma, A0 plakāts")


if __name__ == "__main__":
    if sys.argv[1:] == ["--school-papers"]:
        check_school_papers()
    elif sys.argv[1:] == ["--defense"]:
        check_defense()
    else:
        check()
