#!/usr/bin/env python3
"""Verify Christine Arnold's parents and enrich Jacob Egg's Swiss origin."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "public" / "data" / "dataset.json"
STORIES = ROOT / "public" / "data" / "ancestor-stories.json"

ST_MARY = (
    "Before St. Mary's Catholic Church stood in Lebanon — the parish now known as Assumption of the "
    "Blessed Virgin Mary on Eighth Street — the town held only about 1,434 people, and the tiny band of "
    "Lebanon County Catholics worshipped in an Arnold family home in North Lebanon Township. Missionary "
    "priest Rev. John Beschter, S.J., held Mass there \"until the year 1812.\" Rev. Adam Christ's 1904 "
    "Lebanon County Historical Society paper, I. Daniel Rupp's 1883 county history as used by later writers, "
    "and the modern parish history name Jacob Arnold as the host, likely Jacob Arnold (1796–1876), son of "
    "John Arnold (1765–1822). The 1904 Biographical Annals of Lebanon County names John Arnold, brother of "
    "Hermanus Arnold, directly as the host. Both identifications are kept visible.\n\n"
    "When the community rallied to build St. Mary's, the cornerstone was laid between 1810 and 1812 "
    "depending on the source: the parish history says 1810, while Rev. Christ's paper dates the laying to "
    "October 25, 1812, with carpenter Peter Ruhl, brickmason William Kean, and Mrs. Loffman singing at the "
    "ceremony because the flock had no choir. The church was dedicated in the spring of 1814 by an English "
    "priest from Lancaster whose name the 1904 paper could not recover. The building committee — remembered "
    "as \"the four chief pillars of the little flock\" — was Hermanus (Herman) Arnold, Conrad Allwein, "
    "Jacob Aurentz, and George Zweir. Three of those four men are Luke's direct ancestors. Before the "
    "dedication, each of the four paid $250 out of pocket to clear the remaining £400 building debt."
)


def year_of(value: str | None) -> int | None:
    if not value:
        return None
    digits = "".join(ch if ch.isdigit() else " " for ch in value).split()
    for token in digits:
        if len(token) == 4:
            return int(token)
    return None


def fact(text: str, source: str, url: str | None = None, certainty: str = "secondary") -> dict:
    return {"fact": text, "source": source, "url": url, "certainty": certainty}


def event(date: str | None, place: str | None, title: str, description: str, sources: list[str]) -> dict:
    return {
        "date": date or "",
        "year": year_of(date),
        "place": place,
        "title": title,
        "description": description,
        "sourceIds": sources,
    }


def add_source(data: dict, source: dict) -> None:
    if any(item["id"] == source["id"] for item in data["sources"]):
        return
    data["sources"].append(source)


def add_source_if_missing(person: dict, source_id: str) -> None:
    if source_id not in person["sourceIds"]:
        person["sourceIds"].append(source_id)


def add_spouse(by_id: dict, a: str, b: str) -> None:
    if b not in by_id[a]["spouseIds"]:
        by_id[a]["spouseIds"].append(b)
    if a not in by_id[b]["spouseIds"]:
        by_id[b]["spouseIds"].append(a)


def recompute_ahnentafel(data: dict) -> None:
    by_id = {person["id"]: person for person in data["people"]}
    for person in data["people"]:
        person["ahnenNumbers"] = []
        person["ahnenNumber"] = None

    stack = [(data["rootPersonId"], 1, tuple())]
    seen: set[tuple[str, int]] = set()
    while stack:
        pid, number, path = stack.pop()
        if pid in path:
            raise SystemExit(f"Cycle at {pid}")
        key = (pid, number)
        if key in seen:
            continue
        seen.add(key)
        person = by_id[pid]
        if number not in person["ahnenNumbers"]:
            person["ahnenNumbers"].append(number)
        parents = person.get("parentIds") or []
        next_path = path + (pid,)
        if len(parents) >= 1:
            stack.append((parents[0], number * 2, next_path))
        if len(parents) >= 2:
            stack.append((parents[1], number * 2 + 1, next_path))

    for person in data["people"]:
        numbers = sorted(person["ahnenNumbers"])
        person["ahnenNumbers"] = numbers
        person["ahnenNumber"] = numbers[0] if numbers else None
        if numbers:
            person["generation"] = min(n.bit_length() for n in numbers)
        sides = set()
        for number in numbers:
            cursor = number
            while cursor > 3:
                cursor //= 2
            if cursor == 2:
                sides.add("paternal")
            elif cursor == 3:
                sides.add("maternal")
        if sides == {"paternal", "maternal"}:
            person["branch"] = "both"
        note = person.get("notes") or ""
        cleaned = []
        for sentence in note.replace(" Occupies Ahnentafel", "\nOccupies Ahnentafel").split("\n"):
            text = sentence.strip()
            if not text:
                continue
            if text.startswith("Occupies Ahnentafel") and (
                "because of pedigree collapse" in text
                or text.startswith("Occupies Ahnentafel positions")
            ):
                remainder = ""
                if ". " in text and not text.startswith("Occupies Ahnentafel positions"):
                    remainder = text.split(". ", 1)[1].strip()
                elif text.startswith("Occupies Ahnentafel positions") and ". " in text:
                    remainder = text.split(". ", 1)[1].strip()
                if remainder:
                    cleaned.append(remainder)
                continue
            cleaned.append(text)
        note = " ".join(cleaned).strip()
        if len(numbers) > 1:
            label = "Ahnentafel " + ", ".join(str(n) for n in numbers)
            note = (note + " " if note else "") + f"Occupies {label} because of pedigree collapse."
        person["notes"] = note or None


def rebuild_stories(data: dict) -> None:
    stories = {}
    if STORIES.exists():
        stories = json.loads(STORIES.read_text())
    for person in data["people"]:
        if person.get("living"):
            continue
        if not (person.get("story") or person.get("headline")):
            continue
        stories[person["id"]] = {
            "personId": person["id"],
            "name": person["name"],
            "branch": person["branch"],
            "headline": person.get("headline"),
            "story": person.get("story") or person.get("bio"),
            "newFacts": person.get("newFacts") or [],
            "remainingMystery": person.get("remainingMystery"),
        }
    STORIES.write_text(json.dumps(stories, indent=2, ensure_ascii=False) + "\n")


def add_sources(data: dict) -> None:
    sources = [
        {
            "id": "src-rachs-goshenhoppen-1816-grett-arnold",
            "title": "Goshenhoppen Catholic Marriage Register, 21 April 1816: Samuel Grett and Christine Arnold",
            "url": "https://goreadingberks.com/religion/catholicfaith/history/Marriages%20(1741-1819).pdf",
            "type": "church-record",
            "citation": "Records of the American Catholic Historical Society of Philadelphia, Vol. 11, p. 205; Goshenhoppen / St. Paul's marriage register: \"Grett—Arnold: April 21, 1816, at Reading in presence of the congregation, Samuel, son of Andrew and Elizabeth Grett, and Christine, dau. of John and Eve Arnold.\" FamilySearch ARKs https://www.familysearch.org/ark:/61903/1:1:6CYF-7NN6 and https://www.familysearch.org/ark:/61903/1:1:6CYF-7N6G.",
        },
        {
            "id": "src-fs-ark-6cyf-7nn6",
            "title": "FamilySearch ARK: Grett–Arnold marriage, 1816 (6CYF-7NN6)",
            "url": "https://www.familysearch.org/ark:/61903/1:1:6CYF-7NN6",
            "type": "church-record",
            "citation": "FamilySearch ark:/61903/1:1:6CYF-7NN6, indexed entry for the 21 April 1816 Goshenhoppen marriage of Samuel Grett and Christine Arnold.",
        },
        {
            "id": "src-fs-ark-6cyf-7n6g",
            "title": "FamilySearch ARK: Grett–Arnold marriage, 1816 (6CYF-7N6G)",
            "url": "https://www.familysearch.org/ark:/61903/1:1:6CYF-7N6G",
            "type": "church-record",
            "citation": "FamilySearch ark:/61903/1:1:6CYF-7N6G, companion indexed entry for the 21 April 1816 Goshenhoppen marriage of Samuel Grett and Christine Arnold.",
        },
        {
            "id": "src-census-1850-krith",
            "title": "1850 U.S. Federal Census: Samuel and Christina Krith, Bethel Township, Lebanon County",
            "url": "https://www.familysearch.org/ark:/61903/1:1:M4HR-TCZ",
            "type": "census",
            "citation": "1850 U.S. Federal Census, Bethel Township, Lebanon County, Pennsylvania, FamilySearch ark:/61903/1:1:M4HR-TCZ. Household of Samuel Krith, 55, and Christina Krith, 55, born Pennsylvania, with daughters Kitty, 18, and Elizabeth, 12.",
        },
        {
            "id": "src-census-1860-grate",
            "title": "1860 U.S. Federal Census: Samuel and Christianna Grate, Bethel Township, Lebanon County",
            "url": "https://www.familysearch.org/ark:/61903/1:1:MX5Q-B2P",
            "type": "census",
            "citation": "1860 U.S. Federal Census, Bethel Township, Lebanon County, Pennsylvania, FamilySearch ark:/61903/1:1:MX5Q-B2P; USGenWeb transcription: Samuel Grate, 65, farmer, born Berks County; Christianna Grate, 65, born Lebanon County; Catharine Grate, 28, born Berks County.",
        },
        {
            "id": "src-goshenhoppen-1793-arnold-smidt",
            "title": "Goshenhoppen Catholic Marriage Register, 20 May 1793: John Arnold and Eva Smidt",
            "url": "https://goreadingberks.com/religion/catholicfaith/history/Marriages%20(1741-1819).pdf",
            "type": "church-record",
            "citation": "Goshenhoppen / St. Paul's marriage register: \"ARNOLD, John, 20 May 1793, after the usual banns, before Mass, in the presence of a large congregation, son of John Arnold and his wife Elizabeth, and Eva Smidt, dau of Philip and Ursula Smidt.\"",
        },
        {
            "id": "src-goshenhoppen-mary-eva-baptism-1766",
            "title": "Goshenhoppen baptism: Mary Eva, daughter of Philip and Ursula Schmidt, 1766",
            "url": "https://goreadingberks.com/religion/catholicfaith/history/Baptisms%20(1741-1818).pdf",
            "type": "church-record",
            "citation": "Goshenhoppen / St. Paul's baptism register: \"SCHMIDT, Mary Eva, of Philip Schmidt and his wife Ursula, b 1 Nov 1766, bapt 17 Nov in the parents' house in Macunshi.\" Brother John George, of Philip and Ursula (Zip) Schmidt, was born 23 November 1763.",
        },
        {
            "id": "src-rachs-zip-schmidt",
            "title": "Goshenhoppen register: Philip and Ursula (Zip) Schmidt of Macungie",
            "url": "https://genpa.org/wp-content/uploads/member-collections/fritz-berryman/Father-Schneiders-Goshenhoppen-Registers-1741-1764.pdf",
            "type": "church-record",
            "citation": "Goshenhoppen baptism of John George, of Philip & Ursula (Zip) Schmidt, born November 23, 1763; sponsors George Zip & Eva Zip. RACHS publication of the Goshenhoppen registers, including the Zip/Schmidt Macungie entries cited as Vol. 3:307 in compiled indexes.",
        },
        {
            "id": "src-fs-g8bl-yvt",
            "title": "FamilySearch: Ursula Zip (G8BL-YVT)",
            "url": "https://www.familysearch.org/tree/person/details/G8BL-YVT",
            "type": "familysearch",
            "citation": "FamilySearch Family Tree, person G8BL-YVT, Ursula Zip, wife of Philip Schmidt of Macungie. Treated as probable.",
        },
        {
            "id": "src-hls-egg-family",
            "title": "Historisches Lexikon der Schweiz: Egg (Familie, SO)",
            "url": "https://hls-dhs-dss.ch/de/articles/043720/",
            "type": "encyclopedia",
            "citation": "Thomas Fuchs, \"Egg (Familie, SO),\" Historisches Lexikon der Schweiz. Gunsmith family, Hintersassen in the Solothurn Gäu, citizens of Oberbuchsiten from 1746; Leonz admitted to the Olten gunsmiths' guild in 1750; Durs and Joseph Egg later famous in London. Cites Hans R. Degen, Jahrbuch für Solothurnische Geschichte 69 (1996), 41–62.",
        },
        {
            "id": "src-hls-hintersassen",
            "title": "Historisches Lexikon der Schweiz: Hintersassen",
            "url": "https://hls-dhs-dss.ch/de/articles/015998/",
            "type": "encyclopedia",
            "citation": "André Holenstein, \"Hintersassen,\" Historisches Lexikon der Schweiz. Residents without full citizen rights, paying residence fees and typically barred from land ownership, guild membership, and political rights.",
        },
        {
            "id": "src-wikitree-eck-161",
            "title": "WikiTree Eck-161: Jacobus (Jacob) Egg",
            "url": "https://www.wikitree.com/wiki/Eck-161",
            "type": "compiled-genealogy",
            "citation": "WikiTree Eck-161, Jacobus Eck aka Egg (abt. 1698–1748). Twelve children baptized 1718–1736 in Hagendorf, Egerkingen, and Oberbuchsiten; 1746 land warrant; 1748 will; Marlborough 1741 attribution treated as unproven; parents Hans Rudy Egg and Elisabetha Barbara Bachmann remain disputed.",
        },
        {
            "id": "src-degen-1996-egg",
            "title": "Hans R. Degen, Die Solothurner Büchsenmacherdynastie Egg (1996)",
            "url": "https://doi.org/10.5169/seals-325158",
            "type": "journal-article",
            "citation": "Hans R. Degen, \"Die Solothurner Büchsenmacherdynastie Egg,\" Jahrbuch für Solothurnische Geschichte 69 (1996): 41–62. Places the Catholic Egg gunsmiths as Hintersassen of the Solothurn Gäu from the Blümlismatt / Blüemlismatt above Egerkingen.",
        },
        {
            "id": "src-schweizermonat-durs-egg",
            "title": "Schweizer Monat: Urs Christian Egg, Gun Maker to His Majesty",
            "url": "https://schweizermonat.ch/gun-maker-to-his-majesty/",
            "type": "biography",
            "citation": "Schweizer Monat, \"Urs Christian Egg: Gun Maker to His Majesty,\" 15 September 2025. Durs Egg, grandson of Leonz, became Gun Maker to the Prince of Wales and Duke of York; the family began as Hintersassen.",
        },
        {
            "id": "src-bean-1884-eck",
            "title": "Theodore W. Bean, History of Montgomery County (1884): Jacob Eck",
            "url": None,
            "type": "county-history",
            "citation": "Theodore Weber Bean, History of Montgomery County, Pennsylvania (1884), 1136–1137. Jacob Eck, locksmith, perhaps a widower, arrived with son John possibly in 1746 or near the beginning of the following year; patented 125 acres in Upper Salford.",
        },
        {
            "id": "src-arkey-1992-eck",
            "title": "Helen E. Arkey, Eck Families (1992)",
            "url": None,
            "type": "compiled-genealogy",
            "citation": "Helen E. Arkey, ECK FAMILIES, A Compilation of Eck Families Primarily Listing Descendants of Jacob Egg/Eck and Anna Maria Kilcher (1992). Arrival placed in the mid-1740s before the 3 June 1746 land warrant.",
        },
    ]
    for source in sources:
        add_source(data, source)


def ursula_record() -> dict:
    story = (
        "Ursula Zip lived about 1740 to 1795. The Goshenhoppen registers name her as Ursula, wife of Philip Schmidt of Macungie, "
        "and as Ursula (Zip) when their son John George was baptized after his birth on November 23, 1763. Their daughter Mary Eva, "
        "born November 1, 1766, and baptized November 17 in the parents' house in Macungie, later married John Arnold as Eva Smidt, "
        "\"dau of Philip and Ursula Smidt.\"\n\n"
        "The link is probable. FamilySearch G8BL-YVT supplies the 1740–1795 lifespan and a marriage about 1762 in Macungie, Lehigh County. "
        "Philip Andreas Schmidt is already on this tree as the probable husband of Eva Mary Kuhn and father of Philip Joseph Schmidt. "
        "If that Philip is the same Macungie man who later appears with Ursula, he is a shared ancestor of both the Schmidt-Allwein path and Christine Arnold's maternal path."
    )
    return {
        "id": "p-ursula-zip",
        "name": "Ursula Zip",
        "maidenName": "Zip",
        "birthDate": "1740",
        "birthPlace": "Macungie, Lehigh County, Pennsylvania",
        "deathDate": "1795",
        "deathPlace": None,
        "generation": 9,
        "ahnenNumber": None,
        "ahnenNumbers": [],
        "parentIds": [],
        "spouseIds": ["p-philip-andreas-schmidt"],
        "branch": "both",
        "confidence": "probable",
        "living": False,
        "bio": story,
        "headline": "Zip wife of Philip Schmidt of Macungie, mother of Maria Eva Schmitt",
        "story": story,
        "newFacts": [
            fact(
                "Goshenhoppen baptism of John George, of Philip and Ursula (Zip) Schmidt, born November 23, 1763; sponsors George Zip and Eva Zip.",
                "Goshenhoppen baptism register / RACHS",
                "https://genpa.org/wp-content/uploads/member-collections/fritz-berryman/Father-Schneiders-Goshenhoppen-Registers-1741-1764.pdf",
                "primary",
            ),
            fact(
                "Mary Eva, of Philip Schmidt and his wife Ursula, born November 1, 1766, baptized November 17 in the parents' house in Macungie.",
                "Goshenhoppen baptism register",
                "https://goreadingberks.com/religion/catholicfaith/history/Baptisms%20(1741-1818).pdf",
                "primary",
            ),
            fact(
                "FamilySearch profile G8BL-YVT is the index for Ursula Zip, 1740–1795, married about 1762 at Macungie.",
                "FamilySearch G8BL-YVT",
                "https://www.familysearch.org/tree/person/details/G8BL-YVT",
                "secondary",
            ),
        ],
        "remainingMystery": "Ursula Zip's exact birth year, death date, and parents remain unconfirmed. The 1740–1795 lifespan and the about-1762 Macungie marriage come from FamilySearch G8BL-YVT and compiled indexes, not from a pulled burial record.",
        "lifeEvents": [
            event("1740", "Macungie, Lehigh County, Pennsylvania", "Birth", "Born about 1740.", ["src-fs-g8bl-yvt"]),
            event("about 1762", "Macungie, Lehigh County, Pennsylvania", "Marriage", "Married Philip Schmidt about 1762 at Macungie.", ["src-fs-g8bl-yvt", "src-rachs-zip-schmidt"]),
            event("1795", None, "Death", "Died about 1795.", ["src-fs-g8bl-yvt"]),
        ],
        "sourceIds": [
            "src-fs-g8bl-yvt",
            "src-rachs-zip-schmidt",
            "src-goshenhoppen-mary-eva-baptism-1766",
            "src-goshenhoppen-1793-arnold-smidt",
        ],
        "artifactIds": [],
        "notes": "Probable: attached as Maria Eva Schmitt's mother. Named Ursula (Zip) in the Goshenhoppen baptism of John George Schmidt.",
        "confidenceNote": "Probable: Goshenhoppen registers name Ursula as Philip Schmidt's wife and Maria Eva's mother; FamilySearch G8BL-YVT supplies the 1740–1795 dates.",
    }


def update_people(by_id: dict) -> None:
    christine = by_id["p-christine-arnold"]
    christine.update(
        {
            "birthDate": "January 17, 1795",
            "birthPlace": "Pennsylvania",
            "deathDate": "October 20, 1875",
            "deathPlace": "Pennsylvania",
            "parentIds": ["p-john-arnold-1765", "p-maria-eva-schmitt"],
            "confidence": "verified",
            "headline": "Daughter of John and Eve Arnold, wife of Samuel Greth, on both sides of the tree",
            "confidenceNote": (
                "Verified marriage, parentage, and census identifications. The exact death date October 20, 1875, comes from FamilySearch L55Q-CXQ "
                "and still lacks a Find a Grave or burial-record attachment."
            ),
            "remainingMystery": (
                "Her exact death date, October 20, 1875, comes from FamilySearch L55Q-CXQ and still lacks a Find a Grave or burial-record attachment. "
                "Her marriage, parentage, and the 1850 and 1860 censuses are primary-source verified."
            ),
        }
    )
    christine_story = (
        "Christine Arnold was born on January 17, 1795, in Pennsylvania, and died on October 20, 1875, in Pennsylvania. "
        "The Goshenhoppen Catholic marriage register, published in the Records of the American Catholic Historical Society of Philadelphia, "
        "Volume 11, page 205, records: \"Grett—Arnold: April 21, 1816, at Reading in presence of the congregation, Samuel, son of Andrew and Elizabeth Grett, "
        "and Christine, dau. of John and Eve Arnold.\" That entry identifies her parents as John Arnold and Maria Eva (Eve) Schmitt, already on this tree as the parents of Jacob Arnold.\n\n"
        "The 1850 census of Bethel Township, Lebanon County, lists her as Christina Krith, age 55, born about 1795 in Pennsylvania, with husband Samuel Krith, 55, and daughters Kitty, 18, and Elizabeth, 12. "
        "The 1860 census of the same township lists Christianna Grate, age 65, born in Lebanon County, with husband Samuel Grate, 65, born in Berks County, and daughter Catharine, 28.\n\n"
        "Because Christine is the mother of Elizabeth Greth on Luke's paternal Arnold path and of Mary Greth on the maternal Hartman path, linking her parents joins those two sides of the tree to the Lebanon Arnold household of John and Eve. "
        "John Arnold and Maria Eva Schmitt now stand on both sides of the fan chart."
    )
    christine["bio"] = christine_story
    christine["story"] = christine_story
    christine["newFacts"] = [
        fact(
            "April 21, 1816, at Reading: Samuel, son of Andrew and Elizabeth Grett, married Christine, daughter of John and Eve Arnold.",
            "RACHS Vol. 11, p. 205; Goshenhoppen marriage register",
            "https://www.familysearch.org/ark:/61903/1:1:6CYF-7NN6",
            "primary",
        ),
        fact(
            "1850 census, Bethel Township, Lebanon County: Christina Krith, 55, born Pennsylvania, with Samuel Krith, 55, and daughters Kitty, 18, and Elizabeth, 12.",
            "1850 U.S. Federal Census, FamilySearch M4HR-TCZ",
            "https://www.familysearch.org/ark:/61903/1:1:M4HR-TCZ",
            "primary",
        ),
        fact(
            "1860 census, Bethel Township, Lebanon County: Christianna Grate, 65, born Lebanon County, with Samuel Grate, 65, born Berks, and daughter Catharine, 28.",
            "1860 U.S. Federal Census, FamilySearch MX5Q-B2P",
            "https://www.familysearch.org/ark:/61903/1:1:MX5Q-B2P",
            "primary",
        ),
        fact(
            "FamilySearch profile L55Q-CXQ supplies birth January 17, 1795, and death October 20, 1875; the death date still lacks a Find a Grave or burial attachment.",
            "FamilySearch L55Q-CXQ",
            "https://www.familysearch.org/tree/person/details/L55Q-CXQ",
            "secondary",
        ),
    ]
    christine["lifeEvents"] = [
        event("January 17, 1795", "Pennsylvania", "Birth", "Born January 17, 1795, in Pennsylvania.", ["src-fs-l55q-cxq"]),
        event(
            "April 21, 1816",
            "Reading, Pennsylvania",
            "Marriage",
            "Married Samuel Grett at Reading in the presence of the congregation; the register names her as Christine, daughter of John and Eve Arnold.",
            ["src-rachs-goshenhoppen-1816-grett-arnold", "src-fs-ark-6cyf-7nn6", "src-fs-ark-6cyf-7n6g"],
        ),
        event(
            "1850",
            "Bethel Township, Lebanon County, Pennsylvania",
            "Census",
            "Listed as Christina Krith, age 55, with Samuel Krith and daughters Kitty and Elizabeth.",
            ["src-census-1850-krith"],
        ),
        event(
            "1860",
            "Bethel Township, Lebanon County, Pennsylvania",
            "Census",
            "Listed as Christianna Grate, age 65, born Lebanon County, with Samuel Grate and daughter Catharine.",
            ["src-census-1860-grate"],
        ),
        event("October 20, 1875", "Pennsylvania", "Death", "Died October 20, 1875, according to FamilySearch L55Q-CXQ.", ["src-fs-l55q-cxq"]),
    ]
    for sid in [
        "src-fs-l55q-cxq",
        "src-rachs-goshenhoppen-1816-grett-arnold",
        "src-fs-ark-6cyf-7nn6",
        "src-fs-ark-6cyf-7n6g",
        "src-census-1850-krith",
        "src-census-1860-grate",
    ]:
        add_source_if_missing(christine, sid)
    christine["notes"] = (
        "Verified: daughter of John Arnold and Eve (Maria Eva) Schmitt. Married Samuel Greth April 21, 1816, at Reading. "
        "1850 Christina Krith and 1860 Christianna Grate in Bethel Township. Death date October 20, 1875, from FamilySearch L55Q-CXQ without a burial attachment."
    )

    john = by_id["p-john-arnold-1765"]
    john.update(
        {
            "birthDate": "May 2, 1765",
            "birthPlace": "Lebanon County, Pennsylvania",
            "deathDate": "March 3, 1822",
            "deathPlace": "North Lebanon Township, Lebanon County, Pennsylvania",
            "confidence": "verified",
            "confidenceNote": None,
            "headline": "Father of Jacob and Christine Arnold, named by the 1904 Annals as host of the Arnold home Masses",
            "remainingMystery": "Whether the Arnold home Masses were hosted by John Arnold or by his son Jacob is still told both ways in the 1904 sources.",
        }
    )
    john_story = (
        "John Arnold was born on May 2, 1765, and died on March 3, 1822, in North Lebanon Township, Lebanon County. "
        "He married Maria Eva Schmitt on May 20, 1793. The Goshenhoppen register names him as the son of John Arnold and his wife Elizabeth, "
        "and names his bride as Eva Smidt, daughter of Philip and Ursula Smidt.\n\n"
        "He is now confirmed on both sides of the tree: through his son Jacob Arnold on the paternal Arnold path, and through his daughter Christine Arnold, "
        "who married Samuel Greth in 1816 and is the mother of both Elizabeth Greth and Mary Greth.\n\n"
        + ST_MARY
        + "\n\nJohn Arnold and Hermanus Arnold are brothers, sons of Johannas Arnold and Anna Elizabeth German. "
        "The 1904 Biographical Annals name John as the host of the home Masses; other 1904 and parish accounts name Jacob Arnold, likely John's son."
    )
    john["bio"] = john_story
    john["story"] = john_story
    john["newFacts"] = [
        fact(
            "Born May 2, 1765; died March 3, 1822, North Lebanon Township, Lebanon County; married Maria Eva Schmitt May 20, 1793.",
            "FamilySearch LHFL-5G1; Goshenhoppen marriage register",
            "https://www.familysearch.org/tree/person/details/LHFL-5G1",
            "secondary",
        ),
        fact(
            "The 1816 Goshenhoppen marriage of Christine, daughter of John and Eve Arnold, confirms John as Christine's father.",
            "RACHS Vol. 11, p. 205",
            "https://www.familysearch.org/ark:/61903/1:1:6CYF-7NN6",
            "primary",
        ),
        fact(
            "The 1904 Biographical Annals name John Arnold as the host of the Lebanon Catholic home Masses.",
            "Biographical Annals of Lebanon County, 1904",
            None,
            "secondary",
        ),
    ]
    john["lifeEvents"] = [
        event("May 2, 1765", "Lebanon County, Pennsylvania", "Birth", "Born May 2, 1765.", ["src-fs-lhfl-5g1"]),
        event(
            "May 20, 1793",
            "Goshenhoppen mission, Pennsylvania",
            "Marriage",
            "Married Eva Smidt, daughter of Philip and Ursula Smidt.",
            ["src-goshenhoppen-1793-arnold-smidt"],
        ),
        event("March 3, 1822", "North Lebanon Township, Lebanon County, Pennsylvania", "Death", "Died March 3, 1822.", ["src-fs-lhfl-5g1"]),
    ]
    add_source_if_missing(john, "src-goshenhoppen-1793-arnold-smidt")
    add_source_if_missing(john, "src-rachs-goshenhoppen-1816-grett-arnold")
    john["notes"] = (
        "Verified: father of Jacob Arnold and of Christine Arnold. Born May 2, 1765; died March 3, 1822, North Lebanon Township. "
        "Named by the 1904 Biographical Annals as host of the Arnold home Masses."
    )

    eva = by_id["p-maria-eva-schmitt"]
    eva.update(
        {
            "name": "Maria Eva Schmitt",
            "maidenName": "Schmitt",
            "birthDate": "November 1, 1766",
            "birthPlace": "Macungie, Lehigh County, Pennsylvania",
            "deathDate": "October 10, 1823",
            "deathPlace": "Lebanon, Pennsylvania",
            "parentIds": ["p-philip-andreas-schmidt", "p-ursula-zip"],
            "confidence": "verified",
            "confidenceNote": None,
            "headline": "Macungie daughter of Philip and Ursula Schmidt, wife of John Arnold",
            "remainingMystery": (
                "Some compiled indexes, including the earlier FamilySearch year on this tree, give her birth as 1763. "
                "The Goshenhoppen baptism of Mary Eva, daughter of Philip and Ursula, is dated November 1, 1766, while brother John George was born November 23, 1763. "
                "The 1766 baptism is followed here."
            ),
        }
    )
    eva_story = (
        "Maria Eva Schmitt was born on November 1, 1766, in Macungie, and was baptized on November 17, 1766, in her parents' house there. "
        "The Goshenhoppen register names her as Mary Eva, daughter of Philip Schmidt and his wife Ursula. "
        "She married John Arnold on May 20, 1793. The marriage entry calls her Eva Smidt, daughter of Philip and Ursula Smidt, and calls John the son of John Arnold and Elizabeth.\n\n"
        "She died on October 10, 1823, in Lebanon. She is the mother of Jacob Arnold and of Christine Arnold, so she now stands on both the paternal Arnold path and the maternal Hartman-Greth path. "
        "Her parents are Philip Andreas Schmidt, already on this tree, and Ursula Zip."
    )
    eva["bio"] = eva_story
    eva["story"] = eva_story
    eva["newFacts"] = [
        fact(
            "Born November 1, 1766; baptized November 17, 1766, in the parents' house in Macungie; daughter of Philip Schmidt and Ursula.",
            "Goshenhoppen baptism register",
            "https://goreadingberks.com/religion/catholicfaith/history/Baptisms%20(1741-1818).pdf",
            "primary",
        ),
        fact(
            "Married John Arnold on May 20, 1793; the register names her Eva Smidt, daughter of Philip and Ursula Smidt.",
            "Goshenhoppen marriage register",
            "https://goreadingberks.com/religion/catholicfaith/history/Marriages%20(1741-1819).pdf",
            "primary",
        ),
        fact(
            "Died October 10, 1823, Lebanon, Pennsylvania.",
            "FamilySearch L24G-YYN",
            "https://www.familysearch.org/tree/person/details/L24G-YYN",
            "secondary",
        ),
    ]
    eva["lifeEvents"] = [
        event("November 1, 1766", "Macungie, Lehigh County, Pennsylvania", "Birth", "Born November 1, 1766, in Macungie.", ["src-goshenhoppen-mary-eva-baptism-1766"]),
        event(
            "November 17, 1766",
            "Macungie, Lehigh County, Pennsylvania",
            "Baptism",
            "Baptized in the parents' house in Macungie; St. Paul's / Goshenhoppen register.",
            ["src-goshenhoppen-mary-eva-baptism-1766"],
        ),
        event("May 20, 1793", "Goshenhoppen mission, Pennsylvania", "Marriage", "Married John Arnold.", ["src-goshenhoppen-1793-arnold-smidt"]),
        event("October 10, 1823", "Lebanon, Pennsylvania", "Death", "Died October 10, 1823, in Lebanon.", ["src-fs-l24g-yyn"]),
    ]
    for sid in [
        "src-fs-l24g-yyn",
        "src-goshenhoppen-mary-eva-baptism-1766",
        "src-goshenhoppen-1793-arnold-smidt",
        "src-rachs-zip-schmidt",
    ]:
        add_source_if_missing(eva, sid)
    eva["notes"] = (
        "Verified: daughter of Philip Schmidt and Ursula Zip; wife of John Arnold; mother of Jacob and Christine Arnold. "
        "Baptism November 17, 1766, Macungie."
    )

    philip = by_id["p-philip-andreas-schmidt"]
    philip_story = (
        "Philip Andreas Schmidt lived from 1715 to 1775. He married Eva Mary Kuhn at Macungie and is placed as Philip Joseph Schmidt's father. "
        "A yellow warning stays because Wave 4 flags a possible conflation of Macungie Schmidt men.\n\n"
        "The Goshenhoppen registers also name a Philip Schmidt of Macungie as the husband of Ursula (Zip) and the father of Mary Eva, born November 1, 1766. "
        "Mary Eva later married John Arnold. If this is the same Philip already on the tree, he is now a shared ancestor of the Schmidt-Allwein path and of Christine Arnold's maternal path. "
        "Eva Mary Kuhn remains his earlier wife on the Philip Joseph line; Ursula Zip is added as the mother of Maria Eva."
    )
    philip["bio"] = philip_story
    philip["story"] = philip_story
    philip["headline"] = "Macungie Schmidt, probable father of Philip Joseph and of Maria Eva, with a conflation warning"
    philip["newFacts"] = [
        fact(
            "FamilySearch profile LW7N-X53 is the Wave 4 index for Philip Andreas Schmidt.",
            "FamilySearch LW7N-X53",
            "https://www.familysearch.org/tree/person/details/LW7N-X53",
            "secondary",
        ),
        fact(
            "Goshenhoppen registers name Philip Schmidt and wife Ursula as parents of John George (born 1763) and Mary Eva (born 1766) in Macungie.",
            "Goshenhoppen baptism register",
            "https://goreadingberks.com/religion/catholicfaith/history/Baptisms%20(1741-1818).pdf",
            "primary",
        ),
    ]
    add_source_if_missing(philip, "src-rachs-zip-schmidt")
    add_source_if_missing(philip, "src-goshenhoppen-mary-eva-baptism-1766")
    philip["notes"] = "Probable: conflation warning on Philip Andreas Schmidt. Linked as father of Philip Joseph Schmidt and of Maria Eva Schmitt."
    philip["confidenceNote"] = "Probable: conflation warning on Philip Andreas Schmidt. The Goshenhoppen registers securely name Philip and Ursula as Maria Eva's parents; whether that Philip is the same man as Eva Mary Kuhn's husband remains the Wave 4 caution."
    philip["remainingMystery"] = "Wave 4 flags a possible conflation of Philip Andreas Schmidt. The Macungie registers name Philip and Ursula as Maria Eva's parents; the earlier Kuhn marriage belongs to the Philip Joseph line."

    johannas = by_id["p-johannas-arnold"]
    extra = (
        " Because John Arnold is now confirmed as the father of Christine Arnold as well as of Jacob Arnold, Johannas also stands on Luke's maternal Hartman path through Christine and Mary Greth."
    )
    if extra.strip() not in (johannas.get("story") or ""):
        johannas["story"] = (johannas.get("story") or johannas.get("bio") or "") + extra
        johannas["bio"] = johannas["story"]

    anna_g = by_id["p-anna-elizabeth-german"]
    extra_g = (
        " Because her son John is now confirmed as Christine Arnold's father, Anna Elizabeth also stands on the maternal Hartman path through Christine and Mary Greth."
    )
    if extra_g.strip() not in (anna_g.get("story") or ""):
        anna_g["story"] = (anna_g.get("story") or anna_g.get("bio") or "") + extra_g
        anna_g["bio"] = anna_g["story"]

    samuel = by_id["p-samuel-greth"]
    samuel_story = (
        "Samuel Greth was born on December 19, 1795, in Berks County, baptized on January 31, 1796, at Goshenhoppen, and died on July 5, 1869. He is buried at St. Mary's in Lebanon. "
        "The Biographical Annals say he \"removed from Reading to Lebanon at an early date in the history of the city.\" The 1850 and 1860 censuses find him in Bethel Township. "
        "He married Christine Arnold on April 21, 1816, at Reading. The Goshenhoppen register names him as Samuel, son of Andrew and Elizabeth Grett, and names Christine as the daughter of John and Eve Arnold.\n\n"
        "Samuel is Elizabeth Greth's father on Luke's paternal Arnold path. Wave 4 also identifies him as the father of Mary Greth, wife of Ericus Joachim Hartman, on Luke's maternal Hartman path. "
        "He is one man, recorded once, and the fan chart can now pulse him as a shared ancestor who unites the two sides of the tree."
    )
    samuel["bio"] = samuel_story
    samuel["story"] = samuel_story
    samuel["notes"] = (
        "Born December 19, 1795, Berks; baptized January 31, 1796, Goshenhoppen; died July 5, 1869; buried St. Mary's, Lebanon. "
        "Married Christine Arnold April 21, 1816, at Reading. Bethel Township 1850/1860."
    )
    add_source_if_missing(samuel, "src-rachs-goshenhoppen-1816-grett-arnold")

    elizabeth = by_id["p-elizabeth-greth"]
    elizabeth_story = (
        "Elizabeth Greth was born on January 20, 1838, and died on May 8, 1898. She married Jonathan Arnold and was the mother of Isabella A. Arnold Seyfert. "
        "Her parents are Samuel Greth and Christine Arnold. Christine is now verified as the daughter of John Arnold and Maria Eva Schmitt."
    )
    elizabeth["bio"] = elizabeth_story
    elizabeth["story"] = elizabeth_story

    jacob_egg = by_id["p-jacob-egg"]
    egg_story = (
        "Jacob Egg was a Catholic gunsmith (Büchsenmacher) and locksmith from the Solothurn Gäu in Switzerland, living at Blümlismatt above Egerkingen. "
        "He was a Hintersasse: a resident without citizen rights. His eldest son Leonz was entered under peregrini, or outsiders, at Hagendorf in 1718. "
        "Hintersassen paid residence fees and were restricted from owning land or holding full guild rights. That legal status likely helped drive the move to Pennsylvania, where Jacob bought 125 acres in Upper Salford.\n\n"
        "Twelve children were baptized between 1718 and 1736 across Hagendorf, Egerkingen, and Oberbuchsiten. The eldest son, Leonz, stayed in Switzerland, won citizenship of Oberbuchsiten in 1746, and joined the Olten gunsmiths' guild in 1750. "
        "Leonz's grandsons Durs and Joseph Egg became famous London gunmakers. Durs Egg was Gunmaker to the Prince of Wales, the future King George IV. "
        "Jacob's 1748 Pennsylvania will mentions sons Durus and Joseph \"now in Germany,\" while Hannes and Anna Maria came to Pennsylvania.\n\n"
        "The claim that Jacob arrived on the Marlborough on September 23, 1741, is doubtful. The passenger Johann Jacob Bück was age 23, Jacob's will signature Egg does not match that list, and adult son Hannes is absent. "
        "Historians Bean (1884), Arkey (1992), Degen (1996), and WikiTree place his actual arrival in 1744–1746, a gap in surviving Philadelphia ship lists, following Europe's 1739–1740 Great Frost and just before his June 3, 1746, Pennsylvania land record. "
        "He died in February 1748 in Upper Salford after leaving a will that year.\n\n"
        "He was the father of Anna Maria Eck, who married Valentine Weibel, and of Johannes Eck, grandfather of Elizabeth Eck Arentz. That is a true pedigree collapse: one immigrant craftsman stands behind both of Philip Allwein's wives' maternal Eck ancestry. "
        "He appears at more than one generation on the fan chart because those two Eck paths are not the same length. His parents remain unattached: Hans Rudy Egg and Elisabetha Barbara Bachmann are unproven and appear to conflate a different Swiss family."
    )
    jacob_egg.update(
        {
            "birthPlace": "Solothurn Gäu, Switzerland",
            "headline": "Solothurn Hintersasse gunsmith, father of two Eck lines, of the London Egg gunmakers' kin",
            "bio": egg_story,
            "story": egg_story,
            "mustRead": True,
            "mustReadReason": "Solothurn Hintersasse gunsmith whose Swiss origin, doubtful 1741 Marlborough attribution, and two Eck lines make him a must-read shared ancestor.",
            "remainingMystery": (
                "Hans Rudy Egg and Elisabetha Barbara Bachmann remain unproven as his parents and appear to conflate a Winterthur family. "
                "The 1741 Marlborough attribution is doubtful; surviving evidence supports an arrival in 1744–1746."
            ),
            "parentIds": [],
        }
    )
    jacob_egg["newFacts"] = [
        fact(
            "Catholic gunsmith and locksmith from the Solothurn Gäu, living at Blümlismatt above Egerkingen; Hintersasse without citizen rights.",
            "Historisches Lexikon der Schweiz, Egg (Familie, SO); Degen 1996",
            "https://hls-dhs-dss.ch/de/articles/043720/",
            "secondary",
        ),
        fact(
            "Twelve children baptized 1718–1736 at Hagendorf, Egerkingen, and Oberbuchsiten; eldest son Leonz entered as peregrini at Hagendorf in 1718.",
            "WikiTree Eck-161; Solothurn Catholic registers",
            "https://www.wikitree.com/wiki/Eck-161",
            "secondary",
        ),
        fact(
            "Leonz became a citizen of Oberbuchsiten in 1746 and joined the Olten gunsmiths' guild in 1750; grandsons Durs and Joseph Egg became London gunmakers, Durs as Gunmaker to the Prince of Wales.",
            "HLS Egg family; Schweizer Monat",
            "https://schweizermonat.ch/gun-maker-to-his-majesty/",
            "secondary",
        ),
        fact(
            "The 1741 Marlborough attribution is doubtful: passenger Johann Jacob Bück was age 23, the will signature Egg does not match, and adult son Hannes is absent. Arrival is placed in 1744–1746, before the June 3, 1746 land record.",
            "WikiTree Eck-161; Bean 1884; Arkey 1992; Degen 1996",
            "https://www.wikitree.com/wiki/Eck-161",
            "secondary",
        ),
        fact(
            "1748 will names sons Durus and Joseph then in Germany, and names Hannes and Anna Maria in Pennsylvania; died February 1748, Upper Salford; 125 acres.",
            "Jacob Egg will, 1748; WikiTree Eck-161",
            "https://www.wikitree.com/wiki/Eck-161",
            "primary",
        ),
    ]
    jacob_egg["lifeEvents"] = [
        event("1698", "Solothurn Gäu, Switzerland", "Birth", "Born about 1698 in the Solothurn Gäu.", ["src-fs-l4t1-vnj", "src-wikitree-eck-161"]),
        event("1718", "Hagendorf, Solothurn, Switzerland", "Baptism of son Leonz", "Eldest son Leonz entered under peregrini / outsiders at Hagendorf.", ["src-wikitree-eck-161", "src-hls-egg-family"]),
        event("1744", "Atlantic crossing", "Immigration window", "Arrival placed in 1744–1746, after the 1739–1740 Great Frost and during a gap in Philadelphia ship lists.", ["src-wikitree-eck-161", "src-bean-1884-eck", "src-degen-1996-egg"]),
        event("June 3, 1746", "Upper Salford, Pennsylvania", "Land warrant", "Pennsylvania land record for 125 acres in Upper Salford.", ["src-wikitree-eck-161", "src-bean-1884-eck"]),
        event("February 13, 1748", "Upper Salford, Montgomery County, Pennsylvania", "Will", "Will naming Hannes, Jacob, Johannes, Durus, Joseph, Anna Maria, and Anna.", ["src-wikitree-eck-161"]),
        event("February 1748", "Upper Salford, Montgomery County, Pennsylvania", "Death", "Died February 1748 in Upper Salford.", ["src-fs-l4t1-vnj"]),
    ]
    for sid in [
        "src-fs-l4t1-vnj",
        "src-hls-egg-family",
        "src-hls-hintersassen",
        "src-wikitree-eck-161",
        "src-degen-1996-egg",
        "src-schweizermonat-durs-egg",
        "src-bean-1884-eck",
        "src-arkey-1992-eck",
    ]:
        add_source_if_missing(jacob_egg, sid)
    jacob_egg["notes"] = (
        "Catholic gunsmith of Blümlismatt above Egerkingen; Hintersasse; 125 acres in Upper Salford. "
        "The 1741 Marlborough attribution is doubtful. Parents Hans Rudy Egg and Elisabetha Barbara Bachmann are not imported."
    )

    anna_maria = by_id["p-anna-maria-eck"]
    anna_story = (
        "Anna Maria Eck was born on February 4, 1727, at Oberbuchsiten in Solothurn, Switzerland, and died on June 13, 1807, at Taneytown, Maryland. She was buried at Bally. "
        "She married Valentine Weibel and was the mother of Anna Catharina Weibel.\n\n"
        "The older \"1722 versus 1727 baptism\" note is resolved: the 1722 baptism belonged to an older sister, Anna Maria Barbara Egg, baptized in 1722. "
        "Luke's ancestor Anna Maria, who married Valentine Weibel, was baptized on February 4, 1727, at Oberbuchsiten. "
        "She was a daughter of Jacob Egg, the same gunmaker who fathered Johannes Eck."
    )
    anna_maria["bio"] = anna_story
    anna_maria["story"] = anna_story
    anna_maria["headline"] = "Swiss-born Eck daughter of Jacob Egg, baptized 1727 at Oberbuchsiten"
    anna_maria["remainingMystery"] = None
    anna_maria["newFacts"] = [
        fact(
            "Baptized February 4, 1727, Oberbuchsiten, Solothurn; died June 13, 1807, Taneytown, Maryland; buried Bally; married Valentine Weibel.",
            "WikiTree Eck-161 children list; FamilySearch LH5Z-XXX",
            "https://www.wikitree.com/wiki/Eck-161",
            "secondary",
        ),
        fact(
            "The 1722 baptism belongs to older sister Anna Maria Barbara Egg (1722), not to Anna Maria who married Valentine Weibel.",
            "WikiTree Eck-161; Oberbuchsiten Catholic registers",
            "https://www.wikitree.com/wiki/Eck-161",
            "secondary",
        ),
    ]
    anna_maria["notes"] = "Baptized February 4, 1727, Oberbuchsiten. The 1722 baptism belongs to sister Anna Maria Barbara Egg. Daughter of Jacob Egg."
    add_source_if_missing(anna_maria, "src-wikitree-eck-161")

    kilcher = by_id["p-anna-kilcher"]
    kilcher_story = (
        "Anna Maria Margaret Kilcher lived about 1700 to about 1740. She is placed as Jacob Egg's wife and the mother of the children baptized in Solothurn between 1718 and 1736. "
        "Her death about 1740 in Switzerland is inferred: Bean (1884) called Jacob \"perhaps a widower,\" and no wife is named in his 1748 Pennsylvania will. The link remains probable."
    )
    kilcher["bio"] = kilcher_story
    kilcher["story"] = kilcher_story
    kilcher["headline"] = "Probable wife of gunmaker Jacob Egg, likely dead in Switzerland before 1746"
    kilcher["confidence"] = "probable"
    kilcher["confidenceNote"] = (
        "Probable: attached as Jacob Egg's wife. Death about 1740 in Switzerland is inferred from Bean (1884) calling Jacob perhaps a widower and from the absence of a wife in the 1748 will."
    )
    kilcher["remainingMystery"] = (
        "No Swiss burial record for Anna Maria Margaret Kilcher has been pulled. Her death about 1740 is inferred from Bean (1884) and from Jacob Egg's 1748 will, which names children but no wife."
    )
    kilcher["notes"] = (
        "Probable: attached as Jacob Egg's wife. Death about 1740 inferred from Bean (1884) and the 1748 will."
    )
    add_source_if_missing(kilcher, "src-bean-1884-eck")
    add_source_if_missing(kilcher, "src-wikitree-eck-161")

    johannes = by_id["p-johannes-eck"]
    johannes_story = (
        "Johannes Eck was the son of Jacob Egg, the Solothurn gunsmith who reached Pennsylvania in the mid-1740s, and the father of Joseph Eck. His wife was Maria Eva Catharine Stahl.\n\n"
        "Johannes is the hinge of an Eck pedigree collapse: his father Jacob Egg was also the father of Anna Maria Eck, who married Valentine Weibel. The same immigrant gunmaker therefore stands behind both Catharine Weibel Allwein and Elizabeth Eck Arentz."
    )
    johannes["bio"] = johannes_story
    johannes["story"] = johannes_story


def update_gaps_places_timeline(data: dict) -> None:
    for gap in data["gapsToConfirm"]:
        if gap.get("question") == "Was Anna Maria Eck baptized in 1722 or 1727?":
            gap["question"] = "Can a Find a Grave or burial record be attached for Christine Arnold's October 20, 1875 death?"
            gap["branch"] = "Both (Arnold / Greth)"
            gap["context"] = (
                "Christine's marriage, parentage, and 1850/1860 censuses are primary-source verified. "
                "The exact death date October 20, 1875, comes from FamilySearch L55Q-CXQ and still lacks a Find a Grave or burial-record attachment. "
                "The former 1722/1727 baptism conflict for Anna Maria Eck is resolved: 1722 belongs to sister Anna Maria Barbara Egg."
            )
            break

    extra_gaps = [
        {
            "branch": "Maternal (Eck)",
            "question": "When exactly did Jacob Egg arrive in Pennsylvania?",
            "context": "The 1741 Marlborough attribution is doubtful. Bean, Arkey, Degen, and WikiTree place arrival in 1744–1746, a gap in surviving Philadelphia ship lists, before the June 3, 1746 land record.",
        },
        {
            "branch": "Paternal / both (Schmidt)",
            "question": "Is Philip Andreas Schmidt, husband of Eva Mary Kuhn, the same Macungie Philip who married Ursula Zip?",
            "context": "Goshenhoppen registers securely name Philip and Ursula as Maria Eva Schmitt's parents. Wave 4 already flags a conflation warning on Philip Andreas Schmidt. The two marriages are kept visible.",
        },
    ]
    existing_q = {gap["question"] for gap in data["gapsToConfirm"]}
    for gap in extra_gaps:
        if gap["question"] not in existing_q:
            data["gapsToConfirm"].append(gap)

    places = {place["id"]: place for place in data["places"]}
    bethel = places["pl-bethel"]
    for pid in ["p-christine-arnold", "p-samuel-greth"]:
        if pid not in bethel["personIds"]:
            bethel["personIds"].append(pid)
    bethel["description"] = (
        "Birthplace of Henry A. Allwein (1837), 1850 census household of Philip Alwine on page 207B, place of death of Philip Allwein (1855), "
        "and 1850/1860 household of Samuel Greth and Christine Arnold."
    )
    gosh = places["pl-goshenhoppen"]
    for pid in ["p-christine-arnold", "p-samuel-greth", "p-john-arnold-1765", "p-maria-eva-schmitt"]:
        if pid not in gosh["personIds"]:
            gosh["personIds"].append(pid)
    gosh["description"] = (
        "Catholic mission whose registers record the 1773 marriage of Conrad Allwein and Catharine Weibel, the 1793 marriage of John Arnold and Eva Smidt, "
        "the 1805 baptism of Elizabeth Arents, and the 1816 marriage of Samuel Grett and Christine Arnold."
    )

    new_places = [
        {
            "id": "pl-macungie",
            "name": "Macungie",
            "region": "Lehigh County, Pennsylvania",
            "country": "United States",
            "lat": 40.5159,
            "lng": -75.5552,
            "yearStart": 1762,
            "yearEnd": 1766,
            "description": "Home of Philip Schmidt and Ursula Zip; birthplace of Maria Eva Schmitt (1766).",
            "personIds": ["p-maria-eva-schmitt", "p-ursula-zip", "p-philip-andreas-schmidt"],
            "eventIds": [],
        },
        {
            "id": "pl-egerkingen",
            "name": "Egerkingen / Blümlismatt",
            "region": "Canton of Solothurn, Gäu",
            "country": "Switzerland",
            "lat": 47.321,
            "lng": 7.792,
            "yearStart": 1718,
            "yearEnd": 1746,
            "description": "Solothurn Gäu home of Catholic gunsmith Jacob Egg, a Hintersasse living at Blümlismatt above Egerkingen, with children baptized at Hagendorf, Egerkingen, and Oberbuchsiten.",
            "personIds": ["p-jacob-egg", "p-anna-kilcher", "p-anna-maria-eck"],
            "eventIds": ["tl-egg-salford-1746"],
        },
        {
            "id": "pl-upper-salford",
            "name": "Upper Salford",
            "region": "Montgomery County, Pennsylvania",
            "country": "United States",
            "lat": 40.297,
            "lng": -75.45,
            "yearStart": 1746,
            "yearEnd": 1748,
            "description": "Where Jacob Egg held 125 acres and died in February 1748.",
            "personIds": ["p-jacob-egg"],
            "eventIds": ["tl-egg-salford-1746"],
        },
    ]
    for place in new_places:
        if place["id"] not in places:
            data["places"].append(place)

    new_timeline = [
        {
            "id": "tl-egg-salford-1746",
            "year": 1746,
            "dateDisplay": "June 3, 1746",
            "category": "event",
            "title": "Jacob Egg holds Pennsylvania land after a mid-1740s arrival",
            "summary": "The June 3, 1746 land record places Jacob Egg in Pennsylvania; the 1741 Marlborough attribution is doubtful.",
            "narrative": (
                "Jacob Egg, Catholic gunsmith of Blümlismatt above Egerkingen, was in Pennsylvania by June 3, 1746, when a land record names him for 125 acres in Upper Salford. "
                "The older claim that he arrived on the Marlborough on September 23, 1741, is doubtful: the passenger Johann Jacob Bück was age 23, the will signature Egg does not match, and adult son Hannes is absent. "
                "Bean, Arkey, Degen, and WikiTree place the arrival in 1744–1746, a gap in surviving Philadelphia ship lists, after Europe's 1739–1740 Great Frost."
            ),
            "personIds": ["p-jacob-egg", "p-anna-maria-eck"],
            "placeId": "pl-upper-salford",
            "artifactIds": [],
            "sourceIds": ["src-wikitree-eck-161", "src-bean-1884-eck", "src-degen-1996-egg", "src-hls-egg-family"],
        },
        {
            "id": "tl-greth-arnold-1816",
            "year": 1816,
            "dateDisplay": "April 21, 1816",
            "category": "event",
            "title": "Samuel Grett marries Christine Arnold at Reading",
            "summary": "The Goshenhoppen register names Christine as the daughter of John and Eve Arnold.",
            "narrative": (
                "On April 21, 1816, at Reading in the presence of the congregation, Samuel, son of Andrew and Elizabeth Grett, married Christine, daughter of John and Eve Arnold. "
                "The entry, published in RACHS Volume 11, page 205, links Christine to John Arnold and Maria Eva Schmitt, already on the tree as Jacob Arnold's parents, and joins the paternal and maternal Greth paths to that Arnold household."
            ),
            "personIds": ["p-christine-arnold", "p-samuel-greth", "p-john-arnold-1765", "p-maria-eva-schmitt"],
            "placeId": "pl-goshenhoppen",
            "artifactIds": [],
            "sourceIds": [
                "src-rachs-goshenhoppen-1816-grett-arnold",
                "src-fs-ark-6cyf-7nn6",
                "src-fs-ark-6cyf-7n6g",
            ],
        },
    ]
    existing_tl = {entry["id"] for entry in data["timeline"]}
    for entry in new_timeline:
        if entry["id"] not in existing_tl:
            data["timeline"].append(entry)


def main() -> None:
    data = json.loads(DATASET.read_text())
    by_id = {person["id"]: person for person in data["people"]}
    original_ids = set(by_id)
    required = [
        "p-christine-arnold",
        "p-john-arnold-1765",
        "p-maria-eva-schmitt",
        "p-philip-andreas-schmidt",
        "p-jacob-egg",
        "p-anna-maria-eck",
        "p-anna-kilcher",
        "p-johannes-eck",
        "p-samuel-greth",
        "p-elizabeth-greth",
    ]
    for pid in required:
        if pid not in by_id:
            raise SystemExit(f"Missing {pid}")
    if "p-ursula-zip" in by_id:
        raise SystemExit("p-ursula-zip already exists")

    add_sources(data)
    ursula = ursula_record()
    data["people"].append(ursula)
    by_id[ursula["id"]] = ursula
    update_people(by_id)
    add_spouse(by_id, "p-philip-andreas-schmidt", "p-ursula-zip")
    add_spouse(by_id, "p-john-arnold-1765", "p-maria-eva-schmitt")
    add_spouse(by_id, "p-samuel-greth", "p-christine-arnold")

    missing = original_ids - {person["id"] for person in data["people"]}
    if missing:
        raise SystemExit(f"Lost original IDs: {sorted(missing)}")

    recompute_ahnentafel(data)
    update_gaps_places_timeline(data)

    data["generatedFrom"] = (
        data["generatedFrom"].rstrip(".")
        + ", Christine Arnold parentage verification and Jacob Egg Swiss-origin enrichment (December 24, 2026)."
    )
    data["ahnentafelNote"] = (
        data["ahnentafelNote"].rstrip(".")
        + ". Linking Christine Arnold to John Arnold and Maria Eva Schmitt adds further collapses: John, Maria Eva, Johannas Arnold, Anna Elizabeth German, "
        "and their ancestors now occupy both the paternal Arnold path and the maternal Hartman-Greth path. "
        "Philip Andreas Schmidt and Ursula Zip likewise stand on both the Schmidt-Allwein path and Christine's maternal path."
    )

    DATASET.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    rebuild_stories(data)
    print(f"Wrote {len(data['people'])} people, {len(data['sources'])} sources")


if __name__ == "__main__":
    main()
