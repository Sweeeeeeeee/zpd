"""Generate the Latvian and English A0 posters from the reported measurements."""

import argparse
from html import escape
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
NAVY = "#142B3A"
INK = "#182F40"
TEAL = "#007867"
AMBER = "#9F472A"
GRAY = "#516675"
RULE = "#CCDCE2"
WHITE = "#FFFFFF"

WORDS = {
    "lv": {
        "school": "RTU Inženierzinātņu vidusskola",
        "title": ("Vieglu ģeometrijas", "risinājumu skeneris"),
        "author": "Darba autors  Aleksandrs Adrians Bičkovs",
        "supervisor": "Darba vadītājs  Artūrs Ķempelis",
        "place": "Rīga, 2026",
        "aim": "Mērķis un jautājums",
        "aim_text": ("Izstrādāt skeneri olimpiāžu uzdevumu atlasei",
                     "pēc risinājuma paņēmieniem un pārbaudīt,",
                     "ko ierobežota meklēšana atklāj par grūtību."),
        "hypothesis": "Hipotēze par riņķa līnijām",
        "hypothesis_text": ("Ar specializētiem likumiem biežāk pietiek ar vienu tēmu.",
                            "No 32 ierakstiem pilnu soļu virkni ar ne vairāk kā vienu",
                            "tēmu ieguva septiņos, ar pilno likumu kopu piecos.",
                            "Nevienu no šīm virknēm pārbaudītājs neapstiprināja."),
        "method": "Meklēšana un pārbaude",
        "steps": (
            ("Ievade", "Formāls zīmējums un mērķis."),
            ("Meklēšana", "Teorēmu kopa un laika budžets."),
            ("Pārbaude", "Pārbauda atrasto soļu pamatojumu."),
        ),
        "proof": "Pārbaudīts piemērs",
        "proof_text": ("AB = DE, pretējās malas ir paralēlas.",
                       "Skeneris izmantoja trijstūru AEF un DBC līdzību."),
        "reference": "Neatrastās konstrukcijas",
        "reference_text": ("Paraugi, kas neparādījās starp četriem priekšlikumiem",
                           "nevienā no 63 modeļu pārbaudēm."),
        "reference_rows": ("1 punkts", "2 punkti", "3 vai vairāk"),
        "paired": "Pārbaudītie uzdevumu kopumi",
        "paired_text": ("Vienāds zīmējums un 15 sekundes vienam mērķim.",
                        "Atgūšanai atvēlēja līdz 3 no 15 sekundēm dedukcijā."),
        "table_heads": ("Izlase", "Pieņemti", "Doti punkti", "+ punkts", "Atgūšana"),
        "table_rows": ("Latvija", "USAMO"),
        "human": "Dalībnieku grūtība",
        "human_text": ("Visos 18 pāros uzdevuma vieta atbilda punktu secībai.",
                       "Skenerim nepietika pierādījumu, lai pārus sakārtotu.",
                       "Pāriem bija kopīgi uzdevumi."),
        "conclusions": "Secinājumi",
        "summary": ("Skeneris palīdz salīdzināt konkrētus risinājumus pēc to paņēmieniem.",
                    "Vairāku punktu konstrukcijas modeļos retāk sakrita ar paraugu.",
                    "Par grūtību dalībniekam spriež pēc punktiem konkrētajā dalībnieku grupā."),
        "source": "Avoti",
        "references": ("LU NMS 2022. gada Atklātā olimpiāde, 9.3. uzdevums. Testa kopa GenesisGeo, Windows mērījumi.",
                       "IMO un LU NMS dalībnieku punkti. Pārbaudītie pierādījumi un ZPD pirmkods pieejami zpd.aniwe.me."),
    },
    "en": {
        "school": "RTU Engineering High School",
        "title": ("A Scanner for Finding Simple", "Solutions to Geometry Problems"),
        "author": "Author  Aleksandrs Adrians Bičkovs",
        "supervisor": "Supervisor  Artūrs Ķempelis",
        "place": "Riga, 2026",
        "aim": "Aim and research question",
        "aim_text": ("Build an olympiad problem scanner that filters",
                     "by solution method. What can bounded search",
                     "establish about difficulty?"),
        "hypothesis": "Circle rule hypothesis",
        "hypothesis_text": ("Specialized rules should find more single-topic routes.",
                            "Across 32 entries, circle rules yielded seven complete",
                            "transcripts using at most one topic. The full set gave five.",
                            "None passed independent verification."),
        "method": "Search and verification",
        "steps": (
            ("Input", "Formal figure and goal."),
            ("Search", "A rule set and a time budget."),
            ("Replay", "Verify the steps of the route."),
        ),
        "proof": "A verified example",
        "proof_text": ("AB = DE, and opposite sides are parallel.",
                       "The scanner used similar triangles AEF and DBC."),
        "reference": "Missed reference constructions",
        "reference_text": ("References absent from the four suggestions",
                           "in every one of 63 model evaluations."),
        "reference_rows": ("1 point", "2 points", "3 or more"),
        "paired": "Verified problem groups",
        "paired_text": ("Same figure and 15 seconds per goal for each policy.",
                        "Recovery used up to 3 of the 15 seconds in deduction."),
        "table_heads": ("Cohort", "Admitted", "Given points", "+ one point", "Recovery"),
        "table_rows": ("Latvia", "USAMO"),
        "human": "Difficulty for contestants",
        "human_text": ("Position agreed with score order in all 18 pairs.",
                       "The scanner had too few verified proofs to rank the pairs.",
                       "The comparisons shared problems."),
        "conclusions": "Conclusions",
        "summary": ("The scanner compares specific proof routes by the methods they use.",
                    "The models matched multi-point references less often.",
                    "Scores from the same contestant group describe difficulty for that group."),
        "source": "Sources",
        "references": ("LU NMS 2022 Latvian Open, Grade 9, problem 3. GenesisGeo test split, Windows experiments.",
                       "IMO and LU NMS score data. Verified proofs and study source at zpd.aniwe.me."),
    },
}


class Poster:
    def __init__(self):
        self.items = [
            '<svg xmlns="http://www.w3.org/2000/svg" width="841mm" height="1189mm" viewBox="0 0 841 1189">',
            '<g font-family="Liberation Sans, Arial, sans-serif">',
        ]

    def rectangle(self, x, y, width, height, color):
        self.items.append(
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{color}"/>'
        )

    def line(self, x1, y1, x2, y2, color=RULE, width=0.6):
        self.items.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>'
        )

    def text(self, x, y, content, size=8.2, *, color=INK, bold=False, align="start"):
        weight = "700" if bold else "400"
        self.items.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{align}">{escape(content)}</text>'
        )

    def lines(self, x, y, lines, step=12, **style):
        for i, line in enumerate(lines):
            self.text(x, y + i * step, line, **style)

    def title(self, x, y, label):
        self.text(x, y, label, size=14, bold=True, color=NAVY)

    def svg(self):
        return "\n".join([*self.items, "</g>", "</svg>", ""])


def load(relative):
    return json.loads((ROOT / relative).read_bytes())


def hexagon(canvas):
    # This editable diagram uses exact opposite edge vectors.
    points = [(489, 399), (551, 318), (679, 324), (753, 407),
              (691, 488), (563, 482)]
    colors = [TEAL, AMBER, NAVY, TEAL, AMBER, NAVY]
    for i, (x, y) in enumerate(points):
        ex, ey = points[(i + 1) % len(points)]
        canvas.line(x, y, ex, ey, colors[i], 2.4)
        dx = -17 if i in (0, 1, 5) else 7
        dy = -9 if i in (1, 2) else 3
        canvas.text(x + dx, y + dy, "ABCDEF"[i], size=9, bold=True)


def render(code, word):
    p = Poster()
    p.rectangle(0, 0, 841, 1189, WHITE)
    p.rectangle(0, 0, 841, 210, NAVY)
    p.text(45, 37, word["school"], size=10, color="#DCECF0")
    p.rectangle(45, 52, 33, 2, "#4DD2BA")
    p.lines(45, 94, word["title"], step=30, size=26, color=WHITE, bold=True)
    p.text(45, 155, word["author"], size=9.5, color=WHITE)
    p.text(45, 172, word["supervisor"], size=9.5, color=WHITE)
    p.text(45, 191, word["place"], size=8.2, color="#DCECF0")

    p.title(45, 259, word["aim"])
    p.lines(45, 285, word["aim_text"])
    p.title(45, 346, word["hypothesis"])
    p.lines(45, 368, word["hypothesis_text"])
    p.title(45, 441, word["method"])
    for i, (label, explanation) in enumerate(word["steps"]):
        y = 472 + i * 27
        p.line(45, y - 15, 394, y - 15)
        p.text(45, y, label, size=8.2, bold=True, color=TEAL)
        p.text(148, y, explanation)
    p.title(445, 259, word["proof"])
    p.lines(445, 286, word["proof_text"])
    hexagon(p)
    p.text(562, 522, "BC = EF", size=13, bold=True, color=TEAL, align="middle")
    p.text(685, 522, "CD = FA", size=13, bold=True, color=TEAL, align="middle")
    p.line(45, 555, 796, 555)

    p.title(45, 592, word["reference"])
    p.lines(45, 618, word["reference_text"])
    cov = load("results/difficulty/dec17/windows-batch.json")["coverage_across_checkpoints"]
    for i, (label, key) in enumerate(zip(word["reference_rows"], ("one", "two", "three_plus"), strict=True)):
        y = 670 + 61 * i
        n = cov[key]["always_missed"]
        total = cov[key]["rows"]
        rate = n / total
        formatted = f"{rate:.1%}"
        if code == "lv":
            formatted = formatted.replace(".", ",")
        p.text(45, y, label, bold=True)
        p.rectangle(45, y + 11, 268 * rate / 0.6, 12, TEAL)
        p.text(54 + 268 * rate / 0.6, y + 22, f"{formatted}  ({n}/{total})", bold=True)
    p.line(45, 840, 313, 840)
    for i in range(4):
        x = 45 + 268 * i / 3
        p.line(x, 838, x, 845)
        p.text(x, 861, f"{20*i}%", size=7.6, color=GRAY, align="middle")

    p.title(445, 592, word["paired"])
    p.lines(445, 618, word["paired_text"])
    columns = (445, 545, 642, 716, 795)
    recovery = load("results/difficulty/dec23/scanner-budget-analysis.json")["traceback_recovery"]["deduction"]
    for j, (x, head) in enumerate(zip(columns, word["table_heads"], strict=True)):
        p.text(x, 670, head, size=8, bold=True, color=TEAL, align="end" if j else "start")
    p.line(445, 679, 796, 679)
    for i, name in enumerate(("latvian", "usamo")):
        row = load(f"results/difficulty/dec19/{name}-policy-final-summary.json")
        n, c = row["groups"], row["counts"]
        values = [word["table_rows"][i], f'{n-c["excluded"]}/{n}',
                  f'{c["both"]+c["loss"]}/{n}', f'{c["both"]+c["gain"]}/{n}',
                  f'{len(recovery[name]["recovery_groups"])}/{n}']
        y = 701 + i * 26
        for j, (x, value) in enumerate(zip(columns, values, strict=True)):
            p.text(x, y, value, size=10, align="end" if j else "start", bold=bool(j))
        p.line(445, y + 8, 796, y + 8)
    p.title(445, 782, word["human"])
    p.lines(445, 807, word["human_text"])
    p.line(45, 890, 796, 890)

    p.title(45, 931, word["conclusions"])
    p.lines(45, 962, word["summary"], step=21, size=8.5)
    p.line(45, 1040, 796, 1040)
    p.text(45, 1075, word["source"], size=9, bold=True, color=NAVY)
    p.lines(45, 1098, word["references"], step=14, size=7.8, color=GRAY)
    return p.svg()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for code, wording in WORDS.items():
        artifact = args.output / f"zpd-plakats-{code}.svg"
        artifact.write_text(render(code, wording), encoding="utf-8")
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o",
                        str(artifact.with_suffix(".pdf")), str(artifact)], check=True)


if __name__ == "__main__":
    main()
