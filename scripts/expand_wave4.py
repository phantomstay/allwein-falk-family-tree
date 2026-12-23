#!/usr/bin/env python3
"""Apply Wave 4 genealogy-sweep discoveries to public/data/dataset.json."""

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


def fs_url(pid: str) -> str:
    return f"https://www.familysearch.org/tree/person/details/{pid}"


def source_id(pid: str) -> str:
    return "src-fs-" + pid.lower()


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


def fs_fact(text: str, pid: str, certainty: str = "secondary") -> dict:
    return fact(text, f"FamilySearch {pid}", fs_url(pid), certainty)


def event(date: str | None, place: str | None, title: str, description: str, sources: list[str]) -> dict | None:
    if not date and not title:
        return None
    return {
        "date": date or "",
        "year": year_of(date),
        "place": place,
        "title": title,
        "description": description,
        "sourceIds": sources,
    }


def person_record(
    *,
    id: str,
    name: str,
    pid: str | None,
    branch: str,
    confidence: str,
    birth_date: str | None = None,
    birth_place: str | None = None,
    death_date: str | None = None,
    death_place: str | None = None,
    maiden: str | None = None,
    headline: str,
    story: str,
    notes: str | None = None,
    confidence_note: str | None = None,
    mystery: str | None = None,
    extra_facts: list[dict] | None = None,
    extra_events: list[dict] | None = None,
    extra_sources: list[str] | None = None,
    must_read: bool = False,
    must_read_reason: str | None = None,
) -> dict:
    sources: list[str] = []
    if pid:
        sources.append(source_id(pid))
    sources.extend(extra_sources or [])
    events = []
    sid = sources[0] if sources else "src-user"
    birth_event = event(birth_date, birth_place, "Birth", f"Born {birth_date}." if birth_date else "Birth recorded.", [sid])
    death_event = event(death_date, death_place, "Death", f"Died {death_date}." if death_date else "Death recorded.", [sid])
    if birth_date and birth_event:
        events.append(birth_event)
    if extra_events:
        events.extend(extra_events)
    if death_date and death_event:
        events.append(death_event)
    facts = []
    if pid:
        facts.append(fs_fact(f"FamilySearch profile {pid} is the Wave 4 index for {name}.", pid))
    if extra_facts:
        facts.extend(extra_facts)
    record = {
        "id": id,
        "name": name,
        "maidenName": maiden,
        "birthDate": birth_date,
        "birthPlace": birth_place,
        "deathDate": death_date,
        "deathPlace": death_place,
        "generation": 0,
        "ahnenNumber": None,
        "ahnenNumbers": [],
        "parentIds": [],
        "spouseIds": [],
        "branch": branch,
        "confidence": confidence,
        "living": False,
        "bio": story,
        "headline": headline,
        "story": story,
        "newFacts": facts,
        "remainingMystery": mystery,
        "lifeEvents": events,
        "sourceIds": sources,
        "artifactIds": [],
        "notes": notes or confidence_note,
        "confidenceNote": confidence_note,
        "pid": pid,
    }
    if must_read:
        record["mustRead"] = True
        record["mustReadReason"] = must_read_reason
    return record


def ensure_source(data: dict, pid: str, name: str) -> str:
    sid = source_id(pid)
    if any(source["id"] == sid for source in data["sources"]):
        return sid
    data["sources"].append(
        {
            "id": sid,
            "title": f"FamilySearch: {name} ({pid})",
            "url": fs_url(pid),
            "type": "familysearch",
            "citation": f"FamilySearch Family Tree, person {pid}, {name}. Wave 4 research pass, December 23, 2026.",
        }
    )
    return sid


def add_source(data: dict, source: dict) -> None:
    if any(item["id"] == source["id"] for item in data["sources"]):
        return
    data["sources"].append(source)


def add_source_if_missing(person: dict, sid: str) -> None:
    if sid not in person["sourceIds"]:
        person["sourceIds"].append(sid)


def add_fact(person: dict, item: dict) -> None:
    facts = person.setdefault("newFacts", [])
    if any(existing.get("fact") == item["fact"] for existing in facts):
        return
    facts.append(item)


def add_event(person: dict, item: dict) -> None:
    events = person.setdefault("lifeEvents", [])
    if any(existing.get("title") == item["title"] and existing.get("date") == item["date"] for existing in events):
        return
    events.append(item)


FIELD_MAP = {
    "birth_date": "birthDate",
    "birth_place": "birthPlace",
    "death_date": "deathDate",
    "death_place": "deathPlace",
    "confidence_note": "confidenceNote",
    "must_read": "mustRead",
    "must_read_reason": "mustReadReason",
}


def patch(person: dict, **fields) -> None:
    mapped = {FIELD_MAP.get(key, key): value for key, value in fields.items()}
    for key, value in mapped.items():
        person[key] = value
    if "story" in mapped and "bio" not in mapped:
        person["bio"] = mapped["story"]
    if "bio" in mapped and "story" not in mapped:
        person["story"] = mapped["bio"]


def append_story(person: dict, extra: str) -> None:
    current = (person.get("story") or person.get("bio") or "").strip()
    extra = extra.strip()
    if extra in current:
        return
    story = f"{current}\n\n{extra}" if current else extra
    person["story"] = story
    person["bio"] = story


def mark_must_read(person: dict, reason: str) -> None:
    person["mustRead"] = True
    person["mustReadReason"] = reason


def link_parents(by_id: dict, child_id: str, father_id: str | None, mother_id: str | None) -> None:
    child = by_id[child_id]
    parents = []
    if father_id:
        parents.append(father_id)
    if mother_id:
        parents.append(mother_id)
    child["parentIds"] = parents
    if father_id and mother_id:
        father = by_id[father_id]
        mother = by_id[mother_id]
        if mother_id not in father["spouseIds"]:
            father["spouseIds"].append(mother_id)
        if father_id not in mother["spouseIds"]:
            mother["spouseIds"].append(father_id)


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


def new_people() -> list[dict]:
    P = person_record
    people: list[dict] = []

    def add(**kwargs):
        people.append(P(**kwargs))

    # --- Hartman Gen 7–9 ---
    add(id="p-michael-hartman-iii", name="Michael Hartman III", pid="L554-CQT", branch="maternal-hartman",
        confidence="verified", birth_date="March 1786", death_date="February 21, 1864",
        death_place="Lebanon, Pennsylvania",
        headline="St. Mary's Hartman father of Ericus Joachim Hartman",
        story="Michael Hartman III was born in March 1786 and died on February 21, 1864. He is buried at St. Mary's in Lebanon. FamilySearch attaches six sources. He and Mary Magdalena Kemp, married February 25, 1816, at Goshenhoppen (Bally), were the parents of Ericus Joachim Hartman.\n\nThe church marriage and St. Mary's burial place this Hartman household inside the same Lebanon Catholic circle that built the parish church a generation earlier.",
        extra_facts=[fs_fact("Born March 1786; died February 21, 1864; buried St. Mary's, Lebanon; 6 sources; married Mary Magdalena Kemp February 25, 1816, at Goshenhoppen.", "L554-CQT")])
    add(id="p-mary-magdalena-kemp", name="Mary Magdalena Kemp", pid="LCPF-R3Z", branch="maternal-hartman",
        confidence="verified", maiden="Kemp", birth_date="March 29, 1795",
        birth_place="Bucksville, Bucks County, Pennsylvania", death_date="June 5, 1877",
        headline="Goshenhoppen-baptized Kemp mother of Ericus Hartman",
        story="Mary Magdalena Kemp was born on March 29, 1795, at Bucksville in Bucks County, and was baptized on April 21, 1795, at Goshenhoppen. She died on June 5, 1877. FamilySearch attaches nine sources. She married Michael Hartman III on February 25, 1816, at Goshenhoppen and was the mother of Ericus Joachim Hartman.\n\nHer baptism keeps the Hartman line inside the Goshenhoppen mission registers that already hold the Allwein, Weibel, and Greth families.",
        extra_facts=[fs_fact("Born March 29, 1795, Bucksville; baptized April 21, 1795, Goshenhoppen; died June 5, 1877; 9 sources.", "LCPF-R3Z", "primary")])
    add(id="p-michael-hartman-1752", name="Michael Hartman", pid="LXSM-3X7", branch="maternal-hartman",
        confidence="verified", birth_date="1752", birth_place="Berks County, Pennsylvania", death_date="about 1818",
        headline="Berks Hartman of the 1790 District Township census",
        story="Michael Hartman was born in 1752 in Berks County and died about 1818. The 1790 census finds him in District Township, Berks County. FamilySearch attaches ten sources. He married Anna Margaret Eckenroth on May 8, 1785, and was the father of Michael Hartman III.\n\nAnna Margaret Eckenroth is kept distinct from his earlier wife Anna Margaret Hammerstein.",
        extra_facts=[fs_fact("Born 1752 Berks; died about 1818; 1790 census District Township; 10 sources; married Anna Margaret Eckenroth May 8, 1785.", "LXSM-3X7")])
    add(id="p-anna-margaret-eckenroth", name="Anna Margaret Eckenroth", pid="LJYQ-VZK", branch="maternal-hartman",
        confidence="verified", maiden="Eckenroth", birth_date="1744", death_date="1808",
        headline="Eckenroth wife of Michael Hartman, distinct from Anna Margaret Hammerstein",
        story="Anna Margaret Eckenroth lived from 1744 to 1808. She married Michael Hartman on May 8, 1785, and was the mother of Michael Hartman III. She is not the same woman as Michael's earlier wife Anna Margaret Hammerstein.",
        extra_facts=[fs_fact("Lived 1744–1808; married Michael Hartman May 8, 1785; distinct from Anna Margaret Hammerstein.", "LJYQ-VZK")])
    add(id="p-john-kemp-jr", name="John Kemp Jr.", pid="LCPF-R2B", branch="maternal-hartman",
        confidence="verified", birth_date="December 4, 1768",
        birth_place="District Township, Berks County, Pennsylvania",
        headline="Goshenhoppen Kemp who administered his father's 158-acre estate",
        story="John Kemp Jr. was born on December 4, 1768, in District Township, Berks County, and was baptized in 1769 at St. Paul's, Goshenhoppen. He administered his father's 158-acre estate in 1808–09. FamilySearch attaches 31 sources. He married Barbara Buck on February 10, 1795, and was the father of Mary Magdalena Kemp.\n\nThe estate administration is a probate fact, not only a compiled-tree assertion.",
        extra_facts=[fs_fact("Born December 4, 1768, District Township; baptized 1769 St. Paul's Goshenhoppen; administered father's 158-acre estate 1808–09; 31 sources.", "LCPF-R2B", "primary")])
    add(id="p-barbara-buck", name="Barbara Buck", pid="27D9-PX4", branch="maternal-hartman",
        confidence="verified", maiden="Buck", birth_date="1777", death_date="1852",
        headline="Buck wife of John Kemp Jr., mother of Mary Magdalena Kemp",
        story="Barbara Buck lived from 1777 to 1852. She married John Kemp Jr. on February 10, 1795, and was the mother of Mary Magdalena Kemp.",
        extra_facts=[fs_fact("Lived 1777–1852; married John Kemp Jr. February 10, 1795.", "27D9-PX4")])
    add(id="p-johann-michael-hartman", name="Johann Michael Hartman", pid="LY6P-LQY", branch="maternal-hartman",
        confidence="probable", birth_date="1713", death_date="1768",
        headline="Probable German Hartman grandfather, with a possible merged generation",
        story="Johann Michael Hartman lived from 1713 to 1768. He married Magdalena Kieffer in 1737 in Germany and is placed as the father of Michael Hartman of Berks County.\n\nA yellow warning stays on this couple. FamilySearch attaches no birth sources, and a sibling born in 1731 suggests that two generations may have been merged.",
        confidence_note="Probable: 0 birth sources; a sibling born in 1731 suggests a possible merged generation.",
        mystery="Birth records and a clean sibling list are still needed to decide whether Johann Michael Hartman is one man or a merged generation.")
    add(id="p-magdalena-kieffer", name="Magdalena Kieffer", pid="L6LF-D7Y", branch="maternal-hartman",
        confidence="probable", maiden="Kieffer", birth_date="1714", death_date="1798",
        headline="Probable Kieffer wife of Johann Michael Hartman",
        story="Magdalena Kieffer lived from 1714 to 1798. She married Johann Michael Hartman in 1737 in Germany. The same yellow warning applies: no birth sources, and a 1731 sibling date that may mean a merged generation.",
        confidence_note="Probable: 0 birth sources; sibling born 1731 suggests a possible merged generation.")
    add(id="p-john-kemp-sr", name="John Kemp", pid="LHM3-D4Q", branch="maternal-hartman",
        confidence="probable", birth_date="1732", death_date="1808",
        headline="Probable Kemp grandfather whose 1777 marriage is late for a 1768 son",
        story="John Kemp lived from 1732 to 1808. FamilySearch places him as the father of John Kemp Jr. and as the husband of Anna Christina Keintz, married in 1777.\n\nA yellow warning is required. John Jr. was born in 1768, nine years before that 1777 marriage, so he was likely the son of an earlier wife.",
        confidence_note="Probable: John Kemp Jr. was born in 1768, before the 1777 marriage to Anna Christina Keintz, so Jr. was likely born to an earlier wife.",
        mystery="The earlier wife who bore John Kemp Jr. in 1768 has not been identified in this record.")
    add(id="p-anna-christina-keintz", name="Anna Christina Keintz", pid="LJPS-6W6", branch="maternal-hartman",
        confidence="probable", maiden="Keintz", birth_date="1738", death_date="1815",
        headline="Probable Keintz wife of John Kemp, married after John Jr.'s birth",
        story="Anna Christina Keintz lived from 1738 to 1815. She married John Kemp in 1777. Because John Kemp Jr. was born in 1768, she is unlikely to be his mother. The link remains probable.",
        confidence_note="Probable: married John Kemp in 1777, after John Kemp Jr.'s 1768 birth.")

    # --- Greth Gen 8–9 ---
    add(id="p-andreas-greth", name="Andreas (Andrew) Greth", pid="LJG9-8QH", branch="both",
        confidence="verified", birth_date="July 17, 1755", birth_place="Berks County, Pennsylvania",
        death_date="October 2, 1811", death_place="Windsor Township, Berks County, Pennsylvania",
        headline="Berks Greth whose estate partition names Samuel as a son",
        story="Andreas, or Andrew, Greth was born on July 17, 1755, in Berks County, and died on October 2, 1811, in Windsor Township. FamilySearch attaches 22 sources. He married Elizabeth Henrich, widow Riffel, on November 17, 1777, in Albany Township. His estate partition explicitly names Samuel as a son.\n\nThat probate naming is why Samuel Greth's parent link is treated as verified, and why the Greth line can now sit on both Luke's paternal Arnold path and his maternal Hartman path.",
        extra_facts=[fs_fact("Born July 17, 1755, Berks; died October 2, 1811, Windsor Township; 22 sources; estate partition names Samuel as son; married Elizabeth Henrich November 17, 1777.", "LJG9-8QH", "primary")])
    add(id="p-elizabeth-henrich-riffel", name="Elizabeth Henrich", pid="G8BG-2K9", branch="both",
        confidence="verified", maiden="Henrich", birth_date="1755", death_date="1838",
        headline="Widow Riffel who married Andrew Greth in 1777",
        story="Elizabeth Henrich lived from 1755 to 1838. She was the widow Riffel when she married Andrew Greth on November 17, 1777, in Albany Township, and she was the mother of Samuel Greth.\n\nShe is not the later Elizabeth Henrich (1783–1841) who married Philip Seifert.",
        extra_facts=[fs_fact("Lived 1755–1838; widow Riffel; married Andrew Greth November 17, 1777, Albany Township.", "G8BG-2K9")])
    add(id="p-andreas-grett-jr", name="Andreas Grett Jr.", pid="LH1C-N3S", branch="both",
        confidence="verified", birth_date="1720", death_date="1811",
        headline="Lotharingian Grett whose papal blessing still hangs in the Bally church museum",
        story="Andreas Grett Jr., also written Gredt or Greth, lived from 1720 to 1811. He married Maria Magdalena Barbary in 1752 at Goshenhoppen and was the father of Andreas Greth, born July 17, 1755.\n\nA real surviving petition and blessing certificate from Pope Benedict XIV is preserved today in the museum of Most Blessed Sacrament Church in Bally, the old Goshenhoppen mission. The petition is for \"Andrew Gredt from Lotharingia, presently in Rome, and going home shortly,\" and asks a plenary indulgence for himself, his relatives to the third degree, and twenty-five other named persons. Historians debate whether the pilgrimage took place before his 1749 emigration on the Phoenix or in 1756. A church booklet dates a Bally Catholic pilgrimage to Rome in 1756; Greth researchers note that the certificate calls him \"from Lotharingia\" rather than from America, which may point to a journey just before the 1749 crossing.\n\nThe document is a primary artifact of this family's Catholic identity, not a later legend.",
        extra_facts=[
            fs_fact("Lived 1720–1811; married Maria Magdalena Barbary 1752 at Goshenhoppen.", "LH1C-N3S"),
            fact("Papal blessing petition for Andrew Gredt from Lotharingia survives in the museum of Most Blessed Sacrament Church, Bally; historians debate 1749 versus 1756.", "PA-Roots / Berks County PAGenWeb transcription of the Bally certificate", "https://www.pa-roots.com/2025/08/14/andrew-gredt-and-the-blessing-from-pope-benedict-xiv/", "primary"),
        ],
        extra_sources=["src-gredt-papal-blessing"],
        must_read=True,
        must_read_reason="A surviving Pope Benedict XIV blessing for Andrew Gredt of Lotharingia is still displayed in the Bally church museum.",
        mystery="Whether the Roman pilgrimage happened before the 1749 Phoenix crossing or in 1756 is still debated.")
    add(id="p-maria-magdalena-barbary", name="Maria Magdalena Barbary", pid="G6VK-T4C", branch="both",
        confidence="probable", maiden="Barbary",
        headline="Probable Barbary wife of Andreas Grett Jr.",
        story="Maria Magdalena Barbary married Andreas Grett Jr. in 1752 at Goshenhoppen and was the mother of Andreas Greth. Her own dates are thin in this record, so the person is kept probable even though the marriage place fits the Goshenhoppen registers.",
        confidence_note="Probable: attached as Andreas Grett Jr.'s wife; dates and source count are thinner than his papal-blessing record.")

    # --- Aurentz / Boyer ---
    add(id="p-maria-catharine-boyer", name="Maria Catharine Boyer", pid="LBWK-1ZR", branch="maternal",
        confidence="verified", maiden="Boyer", birth_date="December 26, 1797",
        birth_place="Lebanon, Pennsylvania", death_date="June 30, 1883",
        headline="Lebanon Boyer, second wife of George Adam Arentz",
        story="Maria Catharine Boyer was born on December 26, 1797, in Lebanon, and died on June 30, 1883. FamilySearch attaches nine sources. She was the second wife of George Adam Arentz, after Margaret Mary Eck died in 1809, and the mother of Catharine Aurentz.\n\nThat second marriage is why Catharine Aurentz and Elizabeth (Eck) Arentz Allwein are half-sisters, and why George Adam Arentz now lights up as a shared ancestor on two maternal paths.",
        extra_facts=[fs_fact("Born December 26, 1797, Lebanon; died June 30, 1883; 9 sources; second wife of George Adam Arentz.", "LBWK-1ZR")])
    add(id="p-johannes-boyer", name="Johannes Boyer", pid="278K-5QY", branch="maternal",
        confidence="verified",
        headline="Boyer father of Maria Catharine Boyer",
        story="Johannes Boyer is placed as the father of Maria Catharine Boyer, with Maria Christine Daub as her mother. FamilySearch attaches 17 sources, so the couple is treated as verified.",
        extra_facts=[fs_fact("17 sources; father of Maria Catharine Boyer; husband of Maria Christine Daub.", "278K-5QY")])
    add(id="p-maria-christine-daub", name="Maria Christine Daub", pid="K89N-J6B", branch="maternal",
        confidence="verified", maiden="Daub",
        headline="Daub mother of Maria Catharine Boyer",
        story="Maria Christine Daub was the wife of Johannes Boyer and the mother of Maria Catharine Boyer. The parent couple is treated as verified with the 17-source Boyer profile.",
        extra_facts=[fs_fact("Wife of Johannes Boyer and mother of Maria Catharine Boyer.", "K89N-J6B")])
    add(id="p-johan-bernhard-arndt", name="Johan Bernhard Arndt", pid="LBPW-F93", branch="maternal",
        confidence="probable",
        headline="Probable Arndt father of Jacob Arentz, with a competing FamilySearch father",
        story="Johan Bernhard Arndt is placed as the father of Jacob (James) Arentz, with Anna Maria Decker as the mother. A yellow warning stays on this couple because FamilySearch also shows a competing father, GTW9-XN9.",
        confidence_note="Probable: competing father GTW9-XN9 is attached on FamilySearch.",
        mystery="Which father, Johan Bernhard Arndt or GTW9-XN9, belongs to Jacob Arentz is still unresolved.")
    add(id="p-anna-maria-decker", name="Anna Maria Decker", pid="LDFQ-TXV", branch="maternal",
        confidence="probable", maiden="Decker",
        headline="Probable Decker mother of Jacob Arentz",
        story="Anna Maria Decker is placed as Johan Bernhard Arndt's wife and as Jacob Arentz's mother. The same competing-parent warning applies.",
        confidence_note="Probable: competing parent set on FamilySearch for Jacob Arentz.")
    add(id="p-michael-boyer", name="Michael Boyer", pid="KZJG-QGZ", branch="maternal",
        confidence="probable",
        headline="Probable Boyer grandfather, with an alternate FamilySearch couple",
        story="Michael Boyer is placed as the father of Johannes Boyer, with Catarina Elizabetha Haag as the mother. A yellow warning stays because FamilySearch also shows an alternate couple, GWQ4-KC3 and L5R9-HJH.",
        confidence_note="Probable: alternate couple GWQ4-KC3 and L5R9-HJH appears on FamilySearch.")
    add(id="p-catarina-elizabetha-haag", name="Catarina Elizabetha Haag", pid="G74Q-G2Z", branch="maternal",
        confidence="probable", maiden="Haag",
        headline="Probable Haag wife of Michael Boyer",
        story="Catarina Elizabetha Haag is placed as Michael Boyer's wife. The alternate FamilySearch couple keeps a yellow warning on this generation.",
        confidence_note="Probable: alternate parents GWQ4-KC3 and L5R9-HJH on FamilySearch.")

    # --- Onofrey ---
    add(id="p-michael-onufrey", name="Michaël Onufreÿ", pid="L6WC-HTS", branch="maternal-hartman",
        confidence="probable", birth_place="Tulčík, Prešov, Slovakia",
        headline="Probable Tulčík father of Joannes Onufreÿ",
        story="Michaël Onufreÿ of Tulčík in Prešov, Slovakia, is placed as the father of Joannes Onufreÿ, the Slovak church-book identity proposed for John George Onofrey. FamilySearch attaches no sources to this couple, so the link stays probable.",
        confidence_note="Probable: 0 attached sources on FamilySearch; Tulčík parent link is not independently documented in this record.")
    add(id="p-elisabetha-peach", name="Elisabetha Peach", pid="L6WC-HT3", branch="maternal-hartman",
        confidence="probable", maiden="Peach", birth_place="Tulčík, Prešov, Slovakia",
        headline="Probable Peach mother of Joannes Onufreÿ",
        story="Elisabetha Peach of Tulčík is placed as Michaël Onufreÿ's wife. With no attached FamilySearch sources, she remains probable.",
        confidence_note="Probable: 0 attached sources on FamilySearch.")

    # --- Arnold / German ---
    add(id="p-james-jacob-arentz", name="James Jacob Arentz", pid="M9PM-9VD", branch="paternal-arnold",
        confidence="probable",
        headline="Probable Arentz father of Margaret Rebecca Arentz",
        story="James Jacob Arentz is placed as the father of Margaret Rebecca Arentz, with Mary Richer as her mother. The link is probable. This record does not merge him with Jacob (James) Arentz (1737–1807), father of George Adam Arentz, because the FamilySearch identifiers differ.",
        confidence_note="Probable: attached as Margaret Rebecca Arentz's father; not merged with Jacob (James) Arentz LCZP-ZMV.")
    add(id="p-mary-richer", name="Mary Richer", pid="KZ88-VQH", branch="paternal-arnold",
        confidence="probable", maiden="Richer",
        headline="Probable Richer mother of Margaret Rebecca Arentz",
        story="Mary Richer is placed as James Jacob Arentz's wife and Margaret Rebecca Arentz's mother. The link is probable.",
        confidence_note="Probable: attached as Margaret Rebecca Arentz's mother.")
    add(id="p-johannas-arnold", name="Johannas Arnold", pid="LZPM-G2W", branch="paternal-arnold",
        confidence="probable", birth_date="January 4, 1717", death_date="1803",
        death_place="Lebanon, Pennsylvania",
        headline="Lebanon Arnold buried in the Old Catholic Cemetery, father of Hermanus and John",
        story="Johannas Arnold was born on January 4, 1717, and died in 1803. He is buried in the Old Catholic Cemetery in Lebanon. Tax records from 1779 to 1800 place him in North Lebanon Township. FamilySearch attaches eight sources. He and Anna Elizabeth German were the parents of brothers Hermanus Arnold (1767–1834) and John Arnold (1765–1822).\n\nA yellow warning remains because FamilySearch lists a birthplace of \"Lebanon, PA\" before the town was founded. The tax list and burial are stronger than that birthplace label.",
        confidence_note="Probable: birthplace listed as Lebanon, PA before the town was founded; tax records and Old Catholic Cemetery burial are stronger than that label.",
        extra_facts=[fs_fact("Born January 4, 1717; died 1803; buried Old Catholic Cemetery, Lebanon; tax records 1779–1800 North Lebanon Township; 8 sources.", "LZPM-G2W")])
    add(id="p-anna-elizabeth-german", name="Anna Elizabeth German", pid="2CY9-4V7", branch="paternal-arnold",
        confidence="verified", maiden="German", birth_date="January 2, 1726",
        birth_place="Reichelsheim, Odenwald, Hessen", death_date="December 26, 1814",
        headline="Odenwald German who immigrated in 1747 and mothered the Lebanon Arnolds",
        story="Anna Elizabeth German was born on January 2, 1726, at Reichelsheim in the Odenwald, Hessen, and died on December 26, 1814. She immigrated to Pennsylvania in 1747. FamilySearch attaches 19 sources. She was the wife of Johannas Arnold and the mother of Hermanus and John Arnold.\n\nPA-Roots Allwein history independently says Catharine Allwein married Hermanus Arnold, son of John and Ann Elizabeth Arnold, which fits this couple if \"John\" is Johannas.",
        extra_facts=[fs_fact("Born January 2, 1726, Reichelsheim/Odenwald; died December 26, 1814; immigrated 1747; 19 sources.", "2CY9-4V7")])
    add(id="p-johann-heinrich-germann", name="Johann Heinrich Germann", pid="K8ZW-BYP", branch="paternal-arnold",
        confidence="probable", birth_date="1674", death_date="1735",
        headline="Probable Germann father of Anna Elizabeth German",
        story="Johann Heinrich Germann lived from 1674 to 1735. He married Anna Barbara Lauber on July 16, 1709, at Reichelsheim and is placed as the father of Anna Elizabeth German. The European parent link is probable.",
        confidence_note="Probable: European parents of Anna Elizabeth German; Wave 4 treats the Hessen link as not fully verified.")
    add(id="p-anna-barbara-lauber", name="Anna Barbara Lauber", pid="L6CQ-686", branch="paternal-arnold",
        confidence="probable", maiden="Lauber", birth_date="1684",
        headline="Probable Lauber mother of Anna Elizabeth German",
        story="Anna Barbara Lauber was born in 1684. She married Johann Heinrich Germann on July 16, 1709, at Reichelsheim. The link is probable.",
        confidence_note="Probable: European mother of Anna Elizabeth German.")
    add(id="p-johann-adam-arnold", name="Johann Adam Arnold", pid="2DXR-LV5", branch="paternal-arnold",
        confidence="probable", birth_date="1680", death_date="September 3, 1762",
        birth_place="Langenleiten, Bavaria",
        headline="Probable Bavarian Arnold, stopped here because three Gen 10 couples compete",
        story="Johann Adam Arnold lived from 1680 to September 3, 1762, at Langenleiten in Bavaria. He is placed as the father of Johannas Arnold, with Eva Walter as the mother. FamilySearch attaches no sources and shows three competing Generation 10 couples, so this chronicle stops here.",
        confidence_note="Probable: 0 sources and 3 competing Generation 10 couples; the line stops at this generation.",
        mystery="Three competing Generation 10 couples are attached above Johann Adam Arnold; none is imported.")
    add(id="p-eva-walter", name="Eva Walter", pid="L4B7-RTR", branch="paternal-arnold",
        confidence="probable", maiden="Walter", birth_date="1685",
        headline="Probable Walter wife of Johann Adam Arnold",
        story="Eva Walter was born in 1685 and is placed as Johann Adam Arnold's wife. The same zero-source, competing-couple warning applies.",
        confidence_note="Probable: 0 sources; competing Arnold parent sets on FamilySearch.")

    # --- Seifert / Seyfert ---
    add(id="p-philip-seifert", name="Philip Seifert", pid="LZ46-S9W", branch="paternal",
        confidence="verified", birth_date="March 15, 1790", birth_place="Goshenhoppen, Pennsylvania",
        death_date="May 20, 1862", death_place="Lebanon, Pennsylvania",
        headline="Goshenhoppen Seifert who died in Lebanon in 1862",
        story="Philip Seifert was born on March 15, 1790, at Goshenhoppen, and died on May 20, 1862, in Lebanon. FamilySearch attaches 12 sources. He married Elizabeth Henrich on June 14, 1812, at Goshenhoppen and was the father of Elizabeth Seifert.\n\nA Civil War note that calls him age 72 in 1862 is ignored as a bogus age statement. His 1862 Lebanon will is the same Phillip Seyfert lead already cited on Elizabeth Seifert's Wave 3 profile.",
        extra_facts=[fs_fact("Born March 15, 1790, Goshenhoppen; died May 20, 1862, Lebanon; 12 sources; married Elizabeth Henrich June 14, 1812.", "LZ46-S9W")])
    add(id="p-elizabeth-henrich-seifert", name="Elizabeth Henrich", pid="L43W-YNP", branch="paternal",
        confidence="verified", maiden="Henrich", birth_date="February 6, 1783",
        birth_place="Berks County, Pennsylvania", death_date="November 2, 1841",
        headline="Berks Henrich wife of Philip Seifert, distinct from the Greth widow",
        story="Elizabeth Henrich was born on February 6, 1783, in Berks County, and died on November 2, 1841. FamilySearch attaches six sources. She married Philip Seifert on June 14, 1812, at Goshenhoppen.\n\nShe is a different woman from Elizabeth Henrich (1755–1838), widow Riffel, who married Andrew Greth.",
        extra_facts=[fs_fact("Born February 6, 1783, Berks; died November 2, 1841; 6 sources; married Philip Seifert June 14, 1812, Goshenhoppen.", "L43W-YNP")])
    add(id="p-joseph-s-seyfert", name="Joseph S. Seyfert", pid="2MRG-Q65", branch="paternal",
        confidence="verified", birth_date="1752", death_date="1821",
        headline="Seyfert husband of Catharine Allwein, daughter of Hans Jacob",
        story="Joseph S. Seyfert lived from 1752 to 1821. He married Catharine Allwein (1755–1829) and was the father of Philip Seifert. This Joseph is not already in the dataset, so he is added here rather than duplicated.\n\nHis wife Catharine is the same Catharine (1755–1829) already named in the chronicle as a daughter of Hans Jacob Allwein and Catharina. Linking her to those existing parents opens another Allwein collapse.",
        extra_facts=[fs_fact("Lived 1752–1821; husband of Catharine Allwein; father of Philip Seifert.", "2MRG-Q65")])
    add(id="p-catharine-allwein-seyfert", name="Catharine Allwein", pid="2MK2-JL6", branch="both",
        confidence="verified", maiden="Allwein", birth_date="1755", death_date="1829",
        headline="Hans Jacob's daughter Catharine, who married Joseph S. Seyfert",
        story="Catharine Allwein lived from 1755 to 1829. She married Joseph S. Seyfert and was the mother of Philip Seifert. The family chronicle already lists Catharine (1755–1829) among the children of Hans Jacob Allwein and Catharina. She is added once and linked to those existing parents so the fan chart can collapse rather than invent a second Catharine.\n\nShe is not Catharine Allwein (1774–1843), Conrad's daughter, who married Hermanus Arnold.",
        extra_facts=[fs_fact("Lived 1755–1829; wife of Joseph S. Seyfert; identified with Hans Jacob Allwein's daughter Catharine.", "2MK2-JL6")])
    add(id="p-philip-heinrich", name="Philip Heinrich", pid="LJ1N-C74", branch="paternal",
        confidence="probable",
        headline="Probable Heinrich father of Elizabeth, with a 1773 marriage-date conflict",
        story="Philip Heinrich is placed as the father of Elizabeth Henrich who married Philip Seifert, with Elizabeth Ann Weibel as the mother. A yellow warning stays because a reported May 16, 1773 Goshenhoppen marriage date is the same day Conrad Allwein married Catharine Weibel at Christian Henrich's house.",
        confidence_note="Probable: May 16, 1773 Goshenhoppen marriage date conflicts with Conrad Allwein's wedding the same day.")
    add(id="p-elizabeth-ann-weibel", name="Elizabeth Ann Weibel", pid="29H3-8FJ", branch="paternal",
        confidence="probable", maiden="Weibel",
        headline="Probable Weibel wife of Philip Heinrich, flagged for the 1773 date",
        story="Elizabeth Ann Weibel is placed as Philip Heinrich's wife. The 1773 marriage-date conflict keeps a yellow warning. She is not merged with Anna Catharine Weibel, Conrad Allwein's wife.",
        confidence_note="Probable: May 16, 1773 marriage date conflicts with Conrad Allwein and Catharine Weibel.")

    # --- Steckbeck / Glick ---
    add(id="p-john-steckbeck", name="John (Johannes) Steckbeck", pid="LHT9-Z4C", branch="paternal-arnold",
        confidence="verified", birth_date="August 15, 1784", death_date="1845",
        headline="Steckbeck father of David, with 13 sources",
        story="John, or Johannes, Steckbeck was born on August 15, 1784, and died in 1845. FamilySearch attaches 13 sources. He and Elizabeth Strohm were the parents of David Steckbeck. The 1904 Biographical Annals already called David Steckbeck one of the best and most prominent farmers of Lebanon County.",
        extra_facts=[fs_fact("Born August 15, 1784; died 1845; 13 sources; father of David Steckbeck.", "LHT9-Z4C")])
    add(id="p-elizabeth-strohm", name="Elizabeth Strohm", pid="LHT9-ZCP", branch="paternal-arnold",
        confidence="verified", maiden="Strohm", birth_date="1788", death_date="1857",
        headline="Strohm mother of David Steckbeck",
        story="Elizabeth Strohm lived from 1788 to 1857. FamilySearch attaches eight sources. She was John Steckbeck's wife and David Steckbeck's mother.",
        extra_facts=[fs_fact("Lived 1788–1857; 8 sources; mother of David Steckbeck.", "LHT9-ZCP")])
    add(id="p-michael-steckbeck-jr", name="Michael Steckbeck Jr.", pid="LHGR-1D9", branch="paternal-arnold",
        confidence="probable",
        headline="Probable Steckbeck grandfather, with unverified 1763 and 1777 candidates",
        story="Michael Steckbeck Jr. is placed as John Steckbeck's father, with Barbara Greiner as the mother. The link is probable. A 1763 Lebanon Township 250-acre land warrant for \"Michael Steckback\" and a 1777–78 Pennsylvania Oath of Allegiance for \"Michael Steckbeck, Jr.\" are unverified historical candidates, not proven identities.",
        confidence_note="Probable: Generation 9 Steckbeck link; 1763 warrant and 1777–78 oath are unverified candidate records.")
    add(id="p-barbara-greiner", name="Barbara Greiner", pid="LCZ4-R1D", branch="paternal-arnold",
        confidence="probable", maiden="Greiner",
        headline="Probable Greiner wife of Michael Steckbeck Jr.",
        story="Barbara Greiner is placed as Michael Steckbeck Jr.'s wife. The link is probable.",
        confidence_note="Probable: Generation 9 Steckbeck mother.")
    add(id="p-henry-strohm", name="Henry Strohm", pid="LJSR-41W", branch="paternal-arnold",
        confidence="probable",
        headline="Probable Strohm father of Elizabeth Strohm",
        story="Henry Strohm is placed as Elizabeth Strohm's father, with Mary Miller as her mother. The link is probable.",
        confidence_note="Probable: Generation 9 Strohm link.")
    add(id="p-mary-miller-strohm", name="Mary Miller", pid="LJSR-WC8", branch="paternal-arnold",
        confidence="probable", maiden="Miller",
        headline="Probable Miller mother of Elizabeth Strohm",
        story="Mary Miller is placed as Henry Strohm's wife and Elizabeth Strohm's mother. The link is probable.",
        confidence_note="Probable: Generation 9 Strohm mother.")
    add(id="p-conrad-glueck", name="Conrad Glueck", pid="L65M-88X", branch="paternal-arnold",
        confidence="probable", birth_date="1778", death_date="1849",
        headline="Probable Glueck father of Peter Glick, with messy FamilySearch spouses",
        story="Conrad Glueck lived from 1778 to 1849. FamilySearch attaches eight sources and places him as Peter Glick's father, with Elizabeth Wittemeyer as the mother. The link stays probable because FamilySearch spouse lists on this Glick/Glueck cluster are messy.",
        confidence_note="Probable: messy FamilySearch spouses on the Glick/Glueck cluster; 8 sources on Conrad Glueck.")
    add(id="p-elizabeth-wittemeyer", name="Elizabeth Wittemeyer", pid="L65M-8B3", branch="paternal-arnold",
        confidence="probable", maiden="Wittemeyer", birth_date="1775", death_date="1858",
        headline="Probable Wittemeyer mother of Peter Glick",
        story="Elizabeth Wittemeyer lived from 1775 to 1858. FamilySearch attaches five sources. She is placed as Conrad Glueck's wife. The link remains probable.",
        confidence_note="Probable: Generation 8 Glick mother; FamilySearch spouse lists are messy.")
    add(id="p-ludwig-wittemayer", name="Ludwig Wittemayer", pid="LWJ5-NG3", branch="paternal-arnold",
        confidence="probable",
        headline="Probable Wittemayer father of Elizabeth",
        story="Ludwig Wittemayer is placed as Elizabeth Wittemeyer's father, with Maria Brecht as the mother. The link is probable.",
        confidence_note="Probable: Generation 9 Wittemeyer link.")
    add(id="p-maria-brecht", name="Maria Brecht", pid="LRXN-C77", branch="paternal-arnold",
        confidence="probable", maiden="Brecht",
        headline="Probable Brecht mother of Elizabeth Wittemeyer",
        story="Maria Brecht is placed as Ludwig Wittemayer's wife. The link is probable.",
        confidence_note="Probable: Generation 9 Wittemeyer mother.")

    # --- Throckmorton ---
    add(id="p-job-throckmorton-jr", name="Job Throckmorton Jr.", pid="LCQB-KT6", branch="paternal",
        confidence="verified", birth_date="May 27, 1761",
        birth_place="Freehold, Monmouth County, New Jersey", death_date="April 5, 1839",
        death_place="Freehold, New Jersey",
        headline="Monmouth militia private of 1777–81, 1832 pensioner, father of James Robinson Throckmorton",
        story="Job Throckmorton Jr. was born on May 27, 1761, in Freehold, Monmouth County, New Jersey, and died on April 5, 1839. FamilySearch attaches seven sources. He married Mary Robinson and was the father of James Robinson Throckmorton Sr.\n\nOn his sixteenth birthday, May 27, 1777, he enlisted as a private in Captain Hendrick Smock's Company, 1st Regiment, Monmouth County Militia, under Colonel Asher Holmes. He served alternate months in 1777 and six months in each year from 1778 through 1781. The Battle of Monmouth was fought in his home county on June 28, 1778, during that service. He applied for a Revolutionary pension on July 31, 1832 (S764) and is DAR Patriot A115045.\n\nWave 4 research also reports that he freed enslaved people. A New Jersey slavery record still lists a Job Throckmorton of Freehold as enslaving a man named Tom who ran away in 1825, so the manumission claim is not treated as settled in this chronicle.",
        extra_facts=[
            fs_fact("Born May 27, 1761; died April 5, 1839; 7 sources; father of James Robinson Throckmorton.", "LCQB-KT6"),
            fact("Enlisted May 27, 1777, private, Capt. Hendrick Smock's Co., 1st Monmouth Militia; served 1777–81; pension S764; DAR A115045.", "Find a Grave 15040257 / WikiTree Throckmorton-595 / DAR", "https://www.findagrave.com/memorial/15040257/job-throckmorton", "primary"),
        ],
        extra_sources=["src-job-throckmorton-military"],
        must_read=True,
        must_read_reason="Revolutionary War private in Capt. Smock's Monmouth militia, 1832 pensioner, and father of the Day-Durbin Throckmorton line.",
        mystery="Whether Job Throckmorton Jr. freed enslaved people remains unsettled beside the 1825 Freehold runaway notice for a man named Tom.")
    add(id="p-mary-robinson", name="Mary Robinson", pid="LCX6-J78", branch="paternal",
        confidence="verified", maiden="Robinson", birth_date="July 7, 1767", death_date="October 25, 1808",
        headline="Robinson wife of Job Throckmorton Jr.",
        story="Mary Robinson lived from July 7, 1767, to October 25, 1808. She married Job Throckmorton Jr. on July 29, 1784, and was the mother of James Robinson Throckmorton Sr.",
        extra_facts=[fs_fact("Lived 1767–1808; wife of Job Throckmorton Jr.", "LCX6-J78")])
    add(id="p-job-throckmorton-sr", name="Job Throckmorton Sr.", pid="LZN8-BKH", branch="paternal",
        confidence="verified", birth_date="December 10, 1720", death_date="February 2, 1765",
        death_place="Middletown, Monmouth County, New Jersey",
        headline="Shared Throckmorton ancestor of both James and Jane, buried at Old Topanemus",
        story="Job Throckmorton Sr. was born on December 10, 1720, and died on February 2, 1765. He is buried at Old Topanemus Cemetery in Freehold, New Jersey. FamilySearch attaches 15 sources. He and Mary Morford were the parents of Job Throckmorton Jr. and of Daniel Throckmorton (1734–1798).\n\nBecause James Robinson Throckmorton descends from Job Jr. and Jane Throckmorton descends from Daniel, Job Sr. is a shared ancestor on both of Nancy J. Throckmorton's parental lines. He is recorded once.",
        extra_facts=[fs_fact("Lived 1720–1765; buried Old Topanemus Cemetery, Freehold; 15 sources; father of Job Jr. and Daniel.", "LZN8-BKH")])
    add(id="p-mary-morford", name="Mary Morford", pid="LQRX-XSF", branch="paternal",
        confidence="verified", maiden="Morford", birth_date="May 22, 1723", death_date="April 19, 1790",
        headline="Morford wife of Job Throckmorton Sr.",
        story="Mary Morford lived from May 22, 1723, to April 19, 1790. She was Job Throckmorton Sr.'s wife and the mother of Job Jr. and Daniel.",
        extra_facts=[fs_fact("Lived 1723–1790; wife of Job Throckmorton Sr.", "LQRX-XSF")])
    add(id="p-joseph-robinson", name="Joseph Robinson", pid="LZND-QGG", branch="paternal",
        confidence="probable", birth_date="1743", death_date="1770",
        headline="Probable Robinson father of Mary Robinson",
        story="Joseph Robinson lived from 1743 to 1770. He and Eunice West are placed as Mary Robinson's parents. The link is probable.",
        confidence_note="Probable: Generation 10 Robinson link above Mary Robinson.")
    add(id="p-eunice-west", name="Eunice West", pid="L4JV-1G9", branch="paternal",
        confidence="probable", maiden="West",
        headline="Probable West mother of Mary Robinson",
        story="Eunice West is placed as Joseph Robinson's wife and Mary Robinson's mother. The link is probable.",
        confidence_note="Probable: Generation 10 West link.")
    add(id="p-daniel-throckmorton-1773", name="Daniel Throckmorton", pid="K6ND-STN", branch="paternal",
        confidence="probable", birth_date="1773", death_date="1853",
        headline="Probable father of Jane Throckmorton, with a merge warning",
        story="Daniel Throckmorton lived from 1773 to 1853. FamilySearch attaches 11 sources and places him as Jane Throckmorton's father, with Mary Barcalow as her mother. A yellow warning stays because Wave 4 flags a possible merge of Daniel profiles. Jane's own SAR ancestor number 67186 belongs to her line, not automatically to every Daniel of that name.",
        confidence_note="Probable: merge warning on Daniel Throckmorton profiles; Jane Throckmorton carries SAR #67186.")
    add(id="p-mary-barcalow", name="Mary Barcalow", pid="KCYK-Y9H", branch="paternal",
        confidence="probable", maiden="Barcalow", birth_date="1772", death_date="1833",
        headline="Probable Barcalow mother of Jane Throckmorton",
        story="Mary Barcalow lived from 1772 to 1833. She is placed as Daniel Throckmorton's wife and Jane's mother. The link is probable.",
        confidence_note="Probable: Generation 9 Barcalow link.")
    add(id="p-daniel-throckmorton-1734", name="Daniel Throckmorton", pid="L78K-SGZ", branch="paternal",
        confidence="verified", birth_date="1734", death_date="1798",
        headline="Daniel Throckmorton, son of the shared Job Sr. couple",
        story="Daniel Throckmorton lived from 1734 to 1798. He and Rachel DeMoss were the parents of Daniel Throckmorton (1773–1853). His parents are the same Job Throckmorton Sr. and Mary Morford already on Job Jr.'s line, so this Daniel is linked to those existing IDs rather than duplicated.",
        extra_facts=[fs_fact("Lived 1734–1798; son of Job Throckmorton Sr. and Mary Morford.", "L78K-SGZ")])
    add(id="p-rachel-demoss", name="Rachel DeMoss", pid="L78K-S5T", branch="paternal",
        confidence="probable", maiden="DeMoss",
        headline="Probable DeMoss wife of Daniel Throckmorton",
        story="Rachel DeMoss is placed as the wife of Daniel Throckmorton (1734–1798). The link is probable.",
        confidence_note="Probable: attached as Daniel Throckmorton's wife.")
    add(id="p-joseph-throckmorton", name="Joseph Throckmorton", pid="LCLT-KX6", branch="paternal",
        confidence="verified", birth_date="August 4, 1693", death_date="August 6, 1759",
        death_place="Middletown, Monmouth County, New Jersey",
        headline="Middletown Throckmorton father of Job Sr.",
        story="Joseph Throckmorton lived from August 4, 1693, to August 6, 1759, in Middletown, Monmouth County. He married Mary Alice Cox in 1716 at Middletown and was the father of Job Throckmorton Sr.",
        extra_facts=[fs_fact("Lived 1693–1759; married Mary Alice Cox 1716, Middletown.", "LCLT-KX6")])
    add(id="p-mary-alice-cox", name="Mary Alice Cox", pid="LHJQ-177", branch="paternal",
        confidence="verified", maiden="Cox", birth_date="May 30, 1696", death_date="August 19, 1766",
        headline="Cox wife of Joseph Throckmorton",
        story="Mary Alice Cox lived from May 30, 1696, to August 19, 1766. She married Joseph Throckmorton in 1716 at Middletown.",
        extra_facts=[fs_fact("Lived 1696–1766; married Joseph Throckmorton 1716, Middletown NJ.", "LHJQ-177")])

    # --- Durbin ---
    add(id="p-christopher-durbin", name="Christopher K. Durbin Sr.", pid="L856-QFL", branch="paternal",
        confidence="probable", birth_date="July 13, 1741", birth_place="Baltimore, Maryland",
        death_date="December 19, 1825", death_place="Boonesborough, Kentucky",
        headline="Baltimore-baptized Durbin who died in Kentucky",
        story="Christopher K. Durbin Sr. was born on July 13, 1741, in Baltimore, Maryland, baptized at St. Paul's Episcopal, and died on December 19, 1825, at Boonesborough, Kentucky. FamilySearch attaches eight sources. He and Edith Margaret Logsdon are placed as Stephen Durbin Sr.'s parents. The link is probable.",
        confidence_note="Probable: Generation 9 Durbin link; 8 sources on Christopher, but the parent attachment to Stephen Sr. is not treated as fully verified.",
        extra_facts=[fs_fact("Born July 13, 1741, Baltimore; baptized St. Paul's Episcopal; died December 19, 1825, Boonesborough KY; 8 sources.", "L856-QFL")])
    add(id="p-edith-logsdon", name="Edith Margaret Logsdon", pid="GQ5Z-51G", branch="paternal",
        confidence="probable", maiden="Logsdon",
        headline="Probable Logsdon wife of Christopher Durbin Sr.",
        story="Edith Margaret Logsdon is placed as Christopher K. Durbin Sr.'s wife. The link is probable.",
        confidence_note="Probable: Generation 9 Durbin mother.")
    add(id="p-samuel-durbin", name="Samuel Durbin", pid="LKH9-HKF", branch="paternal",
        confidence="verified", birth_date="about 1698", death_date="after September 19, 1752",
        death_place="Frederick, Maryland",
        headline="Maryland Durbin with 30 sources, living after 1752",
        story="Samuel Durbin was born about 1698 and was still living after September 19, 1752, in Frederick, Maryland. FamilySearch attaches 30 sources. He and Sarah Logsdon were the parents of Christopher K. Durbin Sr.",
        extra_facts=[fs_fact("Born about 1698; alive after September 19, 1752, Frederick MD; 30 sources.", "LKH9-HKF")])
    add(id="p-sarah-logsdon", name="Sarah Logsdon", pid=None, branch="paternal",
        confidence="probable", maiden="Logsdon",
        headline="Probable Logsdon wife of Samuel Durbin",
        story="Sarah Logsdon is placed as Samuel Durbin's wife and Christopher Durbin's mother. Wave 4 did not supply a FamilySearch identifier for her, so she is kept probable.",
        confidence_note="Probable: named as Samuel Durbin's wife; no FamilySearch PID was supplied in the Wave 4 brief.")
    add(id="p-thomas-durbin", name="Thomas Durbin", pid="LRCW-P92", branch="paternal",
        confidence="probable", birth_date="1651", death_date="1699",
        birth_place="Maryland",
        headline="Probable seventeenth-century Maryland Durbin",
        story="Thomas Durbin lived from 1651 to 1699 in Maryland. He is placed as Samuel Durbin's father. The seventeenth-century link is probable.",
        confidence_note="Probable: Generation 11 Maryland Durbin link.")

    # --- Day / Sutton ---
    add(id="p-daniel-day", name="Daniel Day", pid="K2S2-XQP", branch="paternal",
        confidence="verified", birth_date="January 20, 1762",
        birth_place="Morris County, New Jersey", death_date="1811",
        death_place="Washington County, Pennsylvania",
        headline="Morris County Day who died in Washington County",
        story="Daniel Day was born on January 20, 1762, in Morris County, New Jersey, and died in 1811 in Washington County, Pennsylvania. FamilySearch attaches 13 sources. He and Sarah Carnes were the parents of William Day.",
        extra_facts=[fs_fact("Born January 20, 1762, Morris NJ; died 1811 Washington PA; 13 sources.", "K2S2-XQP")])
    add(id="p-sarah-carnes", name="Sarah Carnes", pid="9J7J-SJ5", branch="paternal",
        confidence="verified", maiden="Carnes", birth_date="1765", death_date="1851",
        headline="Carnes wife of Daniel Day",
        story="Sarah Carnes lived from 1765 to 1851. She was Daniel Day's wife and William Day's mother.",
        extra_facts=[fs_fact("Lived 1765–1851; wife of Daniel Day.", "9J7J-SJ5")])
    add(id="p-samuel-t-day", name="Samuel T. Day", pid="LZJG-X64", branch="paternal",
        confidence="probable", birth_date="1730", death_date="1793",
        headline="Probable Day grandfather of Daniel Day",
        story="Samuel T. Day lived from 1730 to 1793. He and Abigail Carter are placed as Daniel Day's parents. The link is probable.",
        confidence_note="Probable: Generation 10 Day link.")
    add(id="p-abigail-carter", name="Abigail Carter", pid="LZJG-X91", branch="paternal",
        confidence="probable", maiden="Carter", birth_date="1732", death_date="1806",
        headline="Probable Carter wife of Samuel T. Day",
        story="Abigail Carter lived from 1732 to 1806. She is placed as Samuel T. Day's wife. The link is probable.",
        confidence_note="Probable: Generation 10 Day mother.")
    add(id="p-joshua-sutton", name="Joshua Sutton", pid="27ST-1NV", branch="paternal",
        confidence="probable", birth_date="January 13, 1760",
        birth_place="Middlesex County, New Jersey", death_date="October 2, 1821",
        death_place="Miami County, Ohio",
        headline="Probable Sutton soldier of the Revolution and 1812, with a conflation warning",
        story="Joshua Sutton was born on January 13, 1760, in Middlesex County, New Jersey, and died on October 2, 1821, in Miami County, Ohio. FamilySearch attaches 22 sources. He and Sarah Ann Meyers are placed as Mary Sutton's parents. Revolutionary War service in Virginia, 1777–79, and War of 1812 service are reported. A yellow warning stays because Wave 4 flags a possible conflation of Joshua Sutton records.",
        confidence_note="Probable: conflation warning on Joshua Sutton records despite 22 sources and reported Revolutionary and 1812 service.",
        extra_facts=[fs_fact("Born January 13, 1760, Middlesex NJ; died October 2, 1821, Miami OH; 22 sources; Rev War VA 1777–79 and War of 1812; conflation warning.", "27ST-1NV")])
    add(id="p-sarah-ann-meyers", name="Sarah Ann Meyers", pid="96Z6-3RG", branch="paternal",
        confidence="probable", maiden="Meyers",
        headline="Probable Meyers wife of Joshua Sutton",
        story="Sarah Ann Meyers is placed as Joshua Sutton's wife and Mary Sutton's mother. The link is probable.",
        confidence_note="Probable: Generation 9 Sutton mother.")
    add(id="p-jonas-sutton", name="Jonas Sutton Sr.", pid="LHFN-F5P", branch="paternal",
        confidence="probable", birth_date="1721", death_date="1797",
        headline="Probable Sutton grandfather, married at Piscataway",
        story="Jonas Sutton Sr. lived from 1721 to 1797. He married Elizabeth Runyon in 1764 at Piscataway, New Jersey, and is placed as Joshua Sutton's father. The link is probable.",
        confidence_note="Probable: Generation 10 Sutton link.")
    add(id="p-elizabeth-runyon", name="Elizabeth Runyon", pid="9JBG-S5S", branch="paternal",
        confidence="probable", maiden="Runyon", birth_date="1723", death_date="1797",
        headline="Probable Runyon wife of Jonas Sutton Sr.",
        story="Elizabeth Runyon lived from 1723 to 1797. She married Jonas Sutton Sr. in 1764 at Piscataway. The link is probable.",
        confidence_note="Probable: Generation 10 Sutton mother.")

    # --- Falk / Bachstetter / Schwob / Wolf / Schmidt ---
    add(id="p-johann-wilhelm-falk", name="Johann Wilhelm Falk", pid="LDB4-LSG", branch="maternal",
        confidence="probable", birth_date="March 21, 1752",
        birth_place="Tófű, Baranya, Hungary",
        headline="Tófű Falk, baptized at Bikal",
        story="Johann Wilhelm Falk was born on March 21, 1752, at Tófű and was baptized at Bikal in Baranya. He married Anna Catharina Spangenberger in 1770 at Kismányok in Tolna and is placed as Conrad Falk's father. The link is probable.",
        confidence_note="Probable: Generation 9 Falk link above Conrad Falk.")
    add(id="p-anna-catharina-spangenberger", name="Anna Catharina Spangenberger", pid="GJV9-SWL", branch="maternal",
        confidence="probable", maiden="Spangenberger", birth_date="1753",
        headline="Probable Spangenberger wife of Johann Wilhelm Falk",
        story="Anna Catharina Spangenberger was born in 1753. She married Johann Wilhelm Falk in 1770 at Kismányok, Tolna. The link is probable.",
        confidence_note="Probable: Generation 9 Falk mother.")
    add(id="p-johann-adam-falk", name="Johann Adam Falk", pid="MD3L-5RB", branch="maternal",
        confidence="probable", birth_date="1728", death_date="1769",
        headline="Probable 1728 Falk of the Tolna villages",
        story="Johann Adam Falk lived from 1728 to 1769. He married Anna Katharina Rück in 1750 at Izmény, Tolna, and is placed as Johann Wilhelm Falk's father. The link is probable.",
        confidence_note="Probable: Generation 10 Falk link.")
    add(id="p-anna-katharina-ruck", name="Anna Katharina Rück", pid="MD3L-5BS", branch="maternal",
        confidence="probable", maiden="Rück", birth_date="1734", death_date="1770",
        headline="Probable Rück wife of Johann Adam Falk",
        story="Anna Katharina Rück lived from 1734 to 1770. She married Johann Adam Falk in 1750 at Izmény. The link is probable.",
        confidence_note="Probable: Generation 10 Falk mother.")
    add(id="p-georgius-bachstatter", name="Georgius Bachstätter", pid="LCGN-H6X", branch="maternal",
        confidence="verified", birth_date="July 20, 1762", birth_place="Olaszfalu, Hungary",
        death_date="May 14, 1818", death_place="Nagyesztergár, Hungary",
        headline="Olaszfalu Bachstätter with 20 sources",
        story="Georgius Bachstätter was born on July 20, 1762, at Olaszfalu, and died on May 14, 1818, at Nagyesztergár. FamilySearch attaches 20 sources. He and Cecilia Clement were the parents of Josephus Bachstetter. The link is verified.",
        extra_facts=[fs_fact("Born July 20, 1762, Olaszfalu; died May 14, 1818, Nagyesztergár; 20 sources.", "LCGN-H6X")])
    add(id="p-cecilia-clement", name="Cecilia Clement", pid="LCGN-H6F", branch="maternal",
        confidence="verified", maiden="Clement", birth_date="1765",
        headline="Clement wife of Georgius Bachstätter",
        story="Cecilia Clement was born in 1765. She was Georgius Bachstätter's wife and Josephus Bachstetter's mother.",
        extra_facts=[fs_fact("Born 1765; wife of Georgius Bachstätter.", "LCGN-H6F")])
    add(id="p-jacobus-bachstatter", name="Jacobus Bachstätter", pid="GC6Y-3X9", branch="maternal",
        confidence="probable", birth_date="1722", death_date="1784",
        headline="Probable 1722 Bachstätter of Olaszfalu",
        story="Jacobus Bachstätter lived from 1722 to 1784. He married Hellena Rehberger in 1759 at Olaszfalu and is placed as Georgius Bachstätter's father. The link is probable.",
        confidence_note="Probable: Generation 10 Bachstätter link.")
    add(id="p-hellena-rehberger", name="Hellena Rehberger", pid="GC6Y-H6B", branch="maternal",
        confidence="probable", maiden="Rehberger", birth_date="1741",
        headline="Probable Rehberger wife of Jacobus Bachstätter",
        story="Hellena Rehberger was born in 1741. She married Jacobus Bachstätter in 1759 at Olaszfalu. The link is probable.",
        confidence_note="Probable: Generation 10 Bachstätter mother.")
    add(id="p-jacob-schwab-1767", name="Jacob Schwab", pid="KNQ5-R1S", branch="paternal",
        confidence="verified", birth_date="1767", death_date="1853",
        headline="Schwab grandfather with 15 sources",
        story="Jacob Schwab lived from 1767 to 1853. FamilySearch attaches 15 sources. He and Elisabeth Brandt were the parents of Christian Heinrich Schwob. The link is verified.",
        extra_facts=[fs_fact("Lived 1767–1853; 15 sources; father of Christian Heinrich Schwob.", "KNQ5-R1S")])
    add(id="p-elisabeth-brandt", name="Elisabeth Brandt", pid="KNQ5-N78", branch="paternal",
        confidence="verified", maiden="Brandt", birth_date="1773", death_date="1842",
        headline="Brandt wife of Jacob Schwab",
        story="Elisabeth Brandt lived from 1773 to 1842. She was Jacob Schwab's wife.",
        extra_facts=[fs_fact("Lived 1773–1842; wife of Jacob Schwab.", "KNQ5-N78")])
    add(id="p-jacob-schwab-1710", name="Jacob Schwab", pid="GFTP-SK7", branch="paternal",
        confidence="probable", birth_date="1710", death_date="1788",
        headline="Probable elder Jacob Schwab",
        story="Jacob Schwab lived from 1710 to 1788. He and Elisabeth Schlosser are placed as parents of the younger Jacob Schwab. The link is probable.",
        confidence_note="Probable: Generation 10 Schwab link.")
    add(id="p-elisabeth-schlosser", name="Elisabeth Schlosser", pid="G8YJ-H6K", branch="paternal",
        confidence="probable", maiden="Schlosser", birth_date="1726",
        headline="Probable Schlosser wife of the elder Jacob Schwab",
        story="Elisabeth Schlosser was born in 1726. She is placed as the elder Jacob Schwab's wife. The link is probable.",
        confidence_note="Probable: Generation 10 Schwab mother.")
    add(id="p-johan-peter-wolf", name="Johan Peter Wolf", pid="LDTT-Z9F", branch="paternal",
        confidence="probable", birth_date="1750", death_date="1804",
        death_place="Potter Township, Centre County, Pennsylvania",
        headline="Probable Potter Township Wolf father of Abraham",
        story="Johan Peter Wolf lived from 1750 to 1804 in Potter Township, Centre County. He and Catherine Zimmerman are placed as Abraham Wolf's parents. The link is probable.",
        confidence_note="Probable: Generation 9 Wolf link.")
    add(id="p-catherine-zimmerman", name="Catherine Zimmerman", pid="GKXG-7Y6", branch="paternal",
        confidence="probable", maiden="Zimmerman", birth_date="1752", death_date="1818",
        headline="Probable Zimmerman wife of Johan Peter Wolf",
        story="Catherine Zimmerman lived from 1752 to 1818. She is placed as Johan Peter Wolf's wife. The link is probable.",
        confidence_note="Probable: Generation 9 Wolf mother.")
    add(id="p-philip-joseph-schmidt-1747", name="Philip Joseph Schmidt", pid="9J99-4L5", branch="paternal-arnold",
        confidence="verified", birth_date="August 12, 1747",
        birth_place="Lehigh Township, Pennsylvania", death_date="March 6, 1808",
        death_place="Schuylkill County, Pennsylvania",
        headline="Lehigh Schmidt who married Maria Elizabeth Allwein",
        story="Philip Joseph Schmidt was born on August 12, 1747, in Lehigh Township, and died on March 6, 1808, in Schuylkill County. FamilySearch attaches 13 sources. He married Maria Elizabeth Allwein in 1771 and is placed as the father of the younger Philip Joseph Schmidt already on this tree.\n\nMaria Elizabeth is the same Maria Elisabeth (1742–1814) already named in the chronicle as a daughter of Hans Jacob Allwein.",
        extra_facts=[fs_fact("Born August 12, 1747, Lehigh Township; died March 6, 1808, Schuylkill; 13 sources; married Maria Elizabeth Allwein 1771.", "9J99-4L5")])
    add(id="p-maria-elizabeth-allwein", name="Maria Elizabeth Allwein", pid="LD88-B7T", branch="both",
        confidence="verified", maiden="Allwein", birth_date="1742", death_date="1814",
        headline="Hans Jacob's daughter Maria Elisabeth, who married Philip Joseph Schmidt",
        story="Maria Elizabeth Allwein lived from 1742 to 1814. She married Philip Joseph Schmidt in 1771. The family chronicle already lists Maria Elisabeth (1742–1814) among Hans Jacob Allwein and Catharina's children. She is added once and linked to those existing parents.",
        extra_facts=[fs_fact("Lived 1742–1814; married Philip Joseph Schmidt 1771; identified with Hans Jacob's daughter Maria Elisabeth.", "LD88-B7T")])
    add(id="p-philip-andreas-schmidt", name="Philip Andreas Schmidt", pid="LW7N-X53", branch="paternal-arnold",
        confidence="probable", birth_date="1715", death_date="1775",
        headline="Probable Schmidt grandfather, with a conflation warning",
        story="Philip Andreas Schmidt lived from 1715 to 1775. He married Eva Mary Kuhn in 1743 at Macungie and is placed as Philip Joseph Schmidt's father. A yellow warning stays because Wave 4 flags a possible conflation.",
        confidence_note="Probable: conflation warning on Philip Andreas Schmidt.")
    add(id="p-eva-mary-kuhn", name="Eva Mary Kuhn", pid="L6PN-ZBQ", branch="paternal-arnold",
        confidence="probable", maiden="Kuhn", birth_date="1725", death_date="1798",
        headline="Probable Kuhn wife of Philip Andreas Schmidt",
        story="Eva Mary Kuhn lived from 1725 to 1798. She married Philip Andreas Schmidt in 1743 at Macungie. The link is probable.",
        confidence_note="Probable: Generation 10 Schmidt mother.")

    return people


LINKS = [
    ("p-ericus-hartman", "p-michael-hartman-iii", "p-mary-magdalena-kemp"),
    ("p-michael-hartman-iii", "p-michael-hartman-1752", "p-anna-margaret-eckenroth"),
    ("p-mary-magdalena-kemp", "p-john-kemp-jr", "p-barbara-buck"),
    ("p-michael-hartman-1752", "p-johann-michael-hartman", "p-magdalena-kieffer"),
    ("p-john-kemp-jr", "p-john-kemp-sr", "p-anna-christina-keintz"),
    ("p-mary-greth", "p-samuel-greth", "p-christine-arnold"),
    ("p-samuel-greth", "p-andreas-greth", "p-elizabeth-henrich-riffel"),
    ("p-andreas-greth", "p-andreas-grett-jr", "p-maria-magdalena-barbary"),
    ("p-catharine-aurentz", "p-george-adam-arentz", "p-maria-catharine-boyer"),
    ("p-maria-catharine-boyer", "p-johannes-boyer", "p-maria-christine-daub"),
    ("p-jacob-arentz", "p-johan-bernhard-arndt", "p-anna-maria-decker"),
    ("p-johannes-boyer", "p-michael-boyer", "p-catarina-elizabetha-haag"),
    ("p-john-george-onofrey", "p-michael-onufrey", "p-elisabetha-peach"),
    ("p-polly-arnold-steckbeck", "p-peter-arnold", "p-margaret-arentz"),
    ("p-peter-arnold", "p-hermanus-arnold", "p-catharine-allwein-arnold"),
    ("p-margaret-arentz", "p-james-jacob-arentz", "p-mary-richer"),
    ("p-hermanus-arnold", "p-johannas-arnold", "p-anna-elizabeth-german"),
    ("p-john-arnold-1765", "p-johannas-arnold", "p-anna-elizabeth-german"),
    ("p-anna-elizabeth-german", "p-johann-heinrich-germann", "p-anna-barbara-lauber"),
    ("p-johannas-arnold", "p-johann-adam-arnold", "p-eva-walter"),
    ("p-elizabeth-seifert", "p-philip-seifert", "p-elizabeth-henrich-seifert"),
    ("p-philip-seifert", "p-joseph-s-seyfert", "p-catharine-allwein-seyfert"),
    ("p-elizabeth-henrich-seifert", "p-philip-heinrich", "p-elizabeth-ann-weibel"),
    ("p-catharine-allwein-seyfert", "p-hansjacob", "p-katrina"),
    ("p-david-steckbeck", "p-john-steckbeck", "p-elizabeth-strohm"),
    ("p-john-steckbeck", "p-michael-steckbeck-jr", "p-barbara-greiner"),
    ("p-elizabeth-strohm", "p-henry-strohm", "p-mary-miller-strohm"),
    ("p-peter-glick", "p-conrad-glueck", "p-elizabeth-wittemeyer"),
    ("p-elizabeth-wittemeyer", "p-ludwig-wittemayer", "p-maria-brecht"),
    ("p-james-throckmorton", "p-job-throckmorton-jr", "p-mary-robinson"),
    ("p-job-throckmorton-jr", "p-job-throckmorton-sr", "p-mary-morford"),
    ("p-mary-robinson", "p-joseph-robinson", "p-eunice-west"),
    ("p-jane-throckmorton", "p-daniel-throckmorton-1773", "p-mary-barcalow"),
    ("p-daniel-throckmorton-1773", "p-daniel-throckmorton-1734", "p-rachel-demoss"),
    ("p-daniel-throckmorton-1734", "p-job-throckmorton-sr", "p-mary-morford"),
    ("p-job-throckmorton-sr", "p-joseph-throckmorton", "p-mary-alice-cox"),
    ("p-stephen-durbin-sr", "p-christopher-durbin", "p-edith-logsdon"),
    ("p-christopher-durbin", "p-samuel-durbin", "p-sarah-logsdon"),
    ("p-samuel-durbin", "p-thomas-durbin", None),
    ("p-william-day-sr", "p-daniel-day", "p-sarah-carnes"),
    ("p-daniel-day", "p-samuel-t-day", "p-abigail-carter"),
    ("p-mary-sutton", "p-joshua-sutton", "p-sarah-ann-meyers"),
    ("p-joshua-sutton", "p-jonas-sutton", "p-elizabeth-runyon"),
    ("p-conrad-falk", "p-johann-wilhelm-falk", "p-anna-catharina-spangenberger"),
    ("p-johann-wilhelm-falk", "p-johann-adam-falk", "p-anna-katharina-ruck"),
    ("p-josephus-bachstetter", "p-georgius-bachstatter", "p-cecilia-clement"),
    ("p-georgius-bachstatter", "p-jacobus-bachstatter", "p-hellena-rehberger"),
    ("p-christian-schwob", "p-jacob-schwab-1767", "p-elisabeth-brandt"),
    ("p-jacob-schwab-1767", "p-jacob-schwab-1710", "p-elisabeth-schlosser"),
    ("p-abraham-wolf", "p-johan-peter-wolf", "p-catherine-zimmerman"),
    ("p-philip-schmidt", "p-philip-joseph-schmidt-1747", "p-maria-elizabeth-allwein"),
    ("p-philip-joseph-schmidt-1747", "p-philip-andreas-schmidt", "p-eva-mary-kuhn"),
    ("p-maria-elizabeth-allwein", "p-hansjacob", "p-katrina"),
]


def update_existing(by_id: dict, data: dict) -> None:
    henrik = by_id["p-henrik-falk"]
    patch(
        henrik,
        headline="Csikóstőttős Falk who reached Ellis Island on the Ultonia in 1905",
        notes="Baptized at Mágocs. Arrived Ellis Island March 21, 1905, SS Ultonia from Fiume, manifest T715-0546-310 line 2. 1920 census: Franklin, Milwaukee County, Wisconsin. Buried Greenfield, Wisconsin.",
    )
    append_story(
        henrik,
        "The crossing is no longer only a census year. On March 21, 1905, Henrik arrived at Ellis Island aboard the SS Ultonia, sailing from Fiume. The Statue of Liberty / Ellis Island Foundation arrival record lists him as age 42, married, Hungary / Magyar, manifest T715-0546-310, line 2. Traveling on line 3 of the same manifest was Heinrich Falk, single, age 18, born about 1887 — likely his eldest son or a nephew. Wife Anna Maria Czarth and the younger children were not on this sailing and followed separately. János had already gone ahead in 1903.",
    )
    add_source_if_missing(henrik, "src-ultonias-henrik")
    add_source_if_missing(henrik, "src-ultonias-heinrich")
    add_fact(henrik, fact("Arrived Ellis Island March 21, 1905, SS Ultonia from Fiume, age 42, married, manifest T715-0546-310 line 2.", "Statue of Liberty & Ellis Island Foundation JF37-PPL", "https://www.statueofliberty.org/arrival-details/?id=JF37-PPL", "primary"))
    add_fact(henrik, fact("Heinrich Falk, single, age 18, traveled on line 3 of the same Ultonia manifest.", "Statue of Liberty & Ellis Island Foundation JF37-PPG", "https://www.statueofliberty.org/arrival-details/?id=JF37-PPG", "primary"))
    add_event(henrik, event("March 21, 1905", "Ellis Island, New York", "Arrival on the SS Ultonia", "Arrived from Fiume on the SS Ultonia, manifest T715-0546-310 line 2.", ["src-ultonias-henrik"]))
    mark_must_read(henrik, "Ellis Island arrival on the Ultonia from Fiume, March 21, 1905, with Heinrich Falk on the next manifest line.")

    joseph = by_id["p-joseph-kovach"]
    patch(
        joseph,
        name="Joseph S. Kovach",
        headline="Slovak immigrant of SS. Cyril and Methodius, Sowers Printing retiree, father of Mary Kovach Arnold",
        notes="Official middle initial S. Son Joseph A. Kovach (1909–1991) is a different man. Confirmed immigration 1907. PA Death Certificate #094713 (1960). The 1897 Austria / Fallowfield Township FamilySearch attachment belongs to a different man. 1920 and 1930 censuses: North Cornwall Township.",
        remainingMystery="Joseph's own parents remain unnamed; the 1920 census says both were born in Slovakia.",
    )
    patch(
        joseph,
        story=(
            "Joseph S. Kovach was born on January 6, 1885, and died on October 21, 1960, in North Cornwall Township, Lebanon County. "
            "The official middle initial is S. Joseph A. Kovach (1909–1991) was his son, not this man. Pennsylvania death certificate #094713 records the 1960 death.\n\n"
            "The 1920 and 1930 censuses of North Cornwall Township both record immigration in 1907. A 1897 Austria / Fallowfield Township record attached on FamilySearch belongs to a different man. "
            "The 1920 census records both of Joseph's parents as born in Slovakia, then still Upper Hungary. The family trail ran Pittsburgh (1908) to Wheeling and Pocahontas, West Virginia (1909–1912), then North Cornwall, Lebanon County, by 1915–1920. Daughter Mary M. Kovach was born in Pocahontas on December 1, 1912.\n\n"
            "His October 22, 1960 Lebanon Daily News notice, and the October 25 burial report, place him on Rex Avenue near Broad Street. He belonged to SS. Cyril and Methodius Catholic Church, Lebanon's historic Slovak parish, and to the Holy Name Society. He retired from Sowers Printing Company. Burial was at Holy Cross Cemetery, Section 3 (Find a Grave 69862887). "
            "He and Mary A. Gomboz were also the parents of Helena Teresa Kovach (1918–1991), who became Sister Mary Dolorita, a missionary nun in New Guinea."
        ),
    )
    add_source_if_missing(joseph, "src-phmc-kovach-1960")
    add_source_if_missing(joseph, "src-ldn-kovach-1960")
    add_source_if_missing(joseph, "src-fg-kovach")
    add_fact(joseph, fact("PA Death Certificate #094713 (1960); Holy Cross Cemetery Sec. 3, Find a Grave 69862887.", "PHMC death index / Find a Grave", "https://www.findagrave.com/memorial/69862887", "primary"))
    add_fact(joseph, fact("October 1960 Lebanon Daily News: Rex Ave. near Broad St.; Requiem at SS. Cyril and Methodius; Holy Cross burial.", "Lebanon Daily News, October 25, 1960", "https://newspaperarchive.com/lebanon-daily-news-oct-25-1960-p-1/", "primary"))
    mark_must_read(joseph, "Slovak parish founder-world of SS. Cyril and Methodius, 1907 immigration, and a daughter who became a missionary nun in New Guinea.")

    mary = by_id["p-mary-gomboz"]
    patch(
        mary,
        name="Mary A. Gomboz Kovach",
        headline="Slovak-American mother of Mary Kovach Arnold and of Sister Mary Dolorita",
        notes="Confirmed immigration 1907 with Joseph. PA Death Certificate #44176 (1953). Find a Grave 214911511. Died Lancaster, Pennsylvania, May 12, 1953.",
    )
    append_story(
        mary,
        "Wave 4 confirms her middle initial A. and Pennsylvania death certificate #44176 for the May 12, 1953 death. Find a Grave memorial 214911511 records the burial. Like Joseph, she immigrated in 1907; the 1920 and 1930 North Cornwall censuses agree. Their daughter Helena Teresa Kovach (1918–1991) became Sister Mary Dolorita, a missionary nun in New Guinea.",
    )
    add_source_if_missing(mary, "src-phmc-gomboz-1953")
    add_source_if_missing(mary, "src-fg-gomboz")
    add_fact(mary, fact("PA Death Certificate #44176 (1953); Find a Grave 214911511.", "PHMC death index / Find a Grave", "https://www.findagrave.com/memorial/214911511", "primary"))

    feyerer = by_id["p-joseph-feyerer"]
    patch(
        feyerer,
        headline="Bavarian stone cutter of St. Mary's Cemetery, with a seven-year birth discrepancy",
        notes="St. Mary's gravestone, Find a Grave 60608125: Born Jan. 21, 1815, Died Jan. 8, 1894, Aged 78 Years, 11 Mos., 18 Days. English inscription; no Bavarian town. 1870/1880 censuses and the January 8, 1894 death record ('Joseph Feyner', age 71, 1106 Old Cumberland) point to about 1822–1823.",
        remainingMystery="The gravestone birth of January 21, 1815, still conflicts with census and death-record ages that point to about 1822–1823. No Bavarian town is inscribed.",
    )
    append_story(
        feyerer,
        "The St. Mary's Cemetery stone, Find a Grave memorial 60608125, reads in English: Born Jan. 21, 1815, Died Jan. 8, 1894, Aged 78 Years, 11 Mos., 18 Days. No Bavarian town is inscribed. A seven-year discrepancy remains: the 1870 and 1880 censuses, and the January 8, 1894 death record naming \"Joseph Feyner,\" age 71, of 1106 Old Cumberland, point to a birth about 1822–1823.\n\n"
        "The surname Feyerer / Feuerer / Feyrer is a rare Upper German occupational name from viurære, a fire-stoker in smithies, kilns, or saltworks. Bavarian eu/ei pronunciation explains the 1860 census spelling Feurer. The name clusters in Catholic Old Bavaria and the Bavarian Palatinate.",
    )
    add_source_if_missing(feyerer, "src-fg-feyerer")
    add_fact(feyerer, fact("St. Mary's gravestone: Born Jan. 21, 1815, Died Jan. 8, 1894, Aged 78 Years, 11 Mos., 18 Days.", "Find a Grave 60608125", "https://www.findagrave.com/memorial/60608125", "primary"))
    mark_must_read(feyerer, "Bavarian stone cutter whose St. Mary's stone and rare Feyerer surname still carry a seven-year birth discrepancy.")

    cath_a = by_id["p-catharine-aurentz"]
    patch(
        cath_a,
        headline="Daughter of George Adam Arentz and Maria Catharine Boyer, half-sister of Elizabeth Arentz Allwein",
    )
    append_story(
        cath_a,
        "Wave 4 identifies her parents as George Adam Arentz, already on this tree as the father of Elizabeth (Eck) Arentz Allwein, and his second wife Maria Catharine Boyer. Margaret Mary Eck, Elizabeth's mother, died in 1809. Catharine, born in 1820, is therefore Elizabeth's half-sister, and George Adam Arentz becomes a shared ancestor on two maternal paths.",
    )

    hermanus = by_id["p-hermanus-arnold"]
    patch(
        hermanus,
        birth_place="Lebanon County, Pennsylvania",
        headline="One of the four chief pillars who built St. Mary's and cleared its debt",
        remainingMystery="Whether the Arnold home Masses were hosted by Jacob Arnold or by John Arnold is still told both ways in the 1904 sources.",
    )
    append_story(hermanus, ST_MARY)
    append_story(
        hermanus,
        "The 1904 Biographical Annals call him the pioneer grandfather of Moses Arnold: Moses was grandson of \"Herman Arnold, one of the pioneers of Lebanon county.\" Hermanus and his brother John Arnold are now linked to their parents Johannas Arnold and Anna Elizabeth German.",
    )
    add_source_if_missing(hermanus, "src-st-marys-christ-1904")
    add_source_if_missing(hermanus, "src-beers-1904")
    add_fact(hermanus, fact("Named with Conrad Allwein, Jacob Aurentz, and George Zweir as the men who removed the remaining debt on St. Mary's before the 1814 dedication.", "Rev. Adam Christ, St. Mary's Catholic Church, Lebanon County Historical Society, 1904", "https://ldsgenealogy.com/PA/St-Marys-Catholic-Church-Lebanon-Pa.htm", "primary"))
    mark_must_read(hermanus, "One of the four chief pillars of St. Mary's, and a shared Arnold ancestor on the Moses, Seyfert, and Polly Steckbeck paths.")

    john_a = by_id["p-john-arnold-1765"]
    patch(
        john_a,
        headline="Brother of Hermanus Arnold, named by the 1904 Annals as host of the Arnold home Masses",
    )
    append_story(john_a, ST_MARY)
    append_story(
        john_a,
        "John Arnold (1765–1822) and Hermanus Arnold are brothers, sons of Johannas Arnold and Anna Elizabeth German. The 1904 Biographical Annals name John as the host of the home Masses; other 1904 and parish accounts name Jacob Arnold, likely John's son.",
    )
    add_source_if_missing(john_a, "src-st-marys-christ-1904")
    add_source_if_missing(john_a, "src-beers-1904")

    conrad = by_id["p-conrad"]
    append_story(conrad, ST_MARY)
    add_source_if_missing(conrad, "src-st-marys-christ-1904")
    add_fact(conrad, fact("One of the four men who cleared the remaining St. Mary's building debt before the spring 1814 dedication.", "Rev. Adam Christ, 1904", "https://ldsgenealogy.com/PA/St-Marys-Catholic-Church-Lebanon-Pa.htm", "primary"))
    mark_must_read(conrad, "1773 Sharp Mountain wedding, Revolutionary militia service, shared Allwein ancestor, and one of the four chief pillars of St. Mary's.")

    jacob_ar = by_id["p-jacob-arentz"]
    patch(
        jacob_ar,
        confidence="verified",
        confidence_note=None,
        headline="One of the four chief pillars of St. Mary's, father of George Adam Arentz",
        notes="Verified person with 26 sources. Competing FamilySearch parent sets are imported only as probable, with a yellow warning on Johan Bernhard Arndt.",
        remainingMystery="Which parent set belongs to Jacob Arentz remains open; Wave 4 imports Johan Bernhard Arndt and Anna Maria Decker as probable, with competing father GTW9-XN9 noted.",
    )
    append_story(jacob_ar, ST_MARY)
    add_source_if_missing(jacob_ar, "src-st-marys-christ-1904")
    mark_must_read(jacob_ar, "Württemberg-born Arentz who became one of the four chief pillars of St. Mary's in Lebanon.")

    peter = by_id["p-peter-arnold"]
    patch(
        peter,
        birth_date="1794",
        death_date="1874",
        confidence="verified",
        confidence_note=None,
        headline="Leading member of St. Mary's, son of Hermanus Arnold and Catharine Allwein",
        notes="Born 1794, died 1874; 25 sources. The 1904 Annals call him one of the leading members of St. Mary's Church. The Annals name his wife Barbara Arentz; FamilySearch says Margaret Rebecca Arentz.",
        remainingMystery="The 1904 Annals call Peter's wife Barbara Arentz, while FamilySearch says Margaret Rebecca Arentz.",
    )
    patch(
        peter,
        story=(
            "Peter Arnold lived from 1794 to 1874. FamilySearch attaches 25 sources. He married Margaret Rebecca Arentz and was the father of Jonathan Arnold. "
            "Wave 4 also identifies him as the father of Margaret Mary \"Polly\" Arnold, who married David Steckbeck, so Peter is a shared Arnold ancestor.\n\n"
            "He was the son of Hermanus Arnold and Catharine Allwein, Conrad Allwein's daughter. The 1904 Biographical Annals call Peter \"one of the leading members of St. Mary's Church.\" "
            "The Annals name his wife Barbara Arentz, while FamilySearch says Margaret Rebecca Arentz; both names are kept visible.\n\n"
            + ST_MARY
        ),
    )
    add_source_if_missing(peter, "src-beers-1904")
    add_source_if_missing(peter, "src-st-marys-christ-1904")

    moses = by_id["p-moses-arnold"]
    append_story(
        moses,
        "The 1904 Biographical Annals call Moses \"the oldest dairyman in this section\" and grandson of \"Herman Arnold, one of the pioneers of Lebanon county.\" "
        "The same Arnold Catholic world hosted Mass in an Arnold home before St. Mary's was built. "
        + ST_MARY,
    )
    add_source_if_missing(moses, "src-st-marys-christ-1904")

    margaret_r = by_id["p-margaret-arentz"]
    patch(
        margaret_r,
        birth_date="1797",
        death_date="1860",
        headline="Arentz wife of Peter Arnold; Annals say Barbara, FamilySearch says Margaret Rebecca",
        notes="Probable: attached as Jonathan Arnold's mother. Born 1797, died 1860; 5 sources. The 1904 Annals call Peter Arnold's wife Barbara Arentz.",
        confidence_note="Probable: 5 sources; the 1904 Annals call Peter Arnold's wife Barbara Arentz while FamilySearch says Margaret Rebecca Arentz.",
    )
    append_story(
        margaret_r,
        "Wave 4 supplies dates 1797–1860 and five sources. She is now linked as Polly Arnold's mother as well as Jonathan's. Her parents are imported as James Jacob Arentz and Mary Richer, marked probable, and are not merged with Jacob (James) Arentz of Bally.",
    )

    samuel = by_id["p-samuel-greth"]
    patch(
        samuel,
        birth_date="December 19, 1795",
        birth_place="Berks County, Pennsylvania",
        death_date="July 5, 1869",
        death_place="Lebanon, Pennsylvania",
        confidence="verified",
        confidence_note=None,
        headline="Greth who moved from Reading to Lebanon and unites Luke's paternal and maternal trees",
        notes="Born December 19, 1795, Berks; baptized January 31, 1796, Goshenhoppen; died July 5, 1869; buried St. Mary's, Lebanon. Married Christine Arnold April 21, 1816, Washington Township, Schuylkill County. Bethel Township 1850/1860.",
    )
    patch(
        samuel,
        story=(
            "Samuel Greth was born on December 19, 1795, in Berks County, baptized on January 31, 1796, at Goshenhoppen, and died on July 5, 1869. He is buried at St. Mary's in Lebanon. "
            "The Biographical Annals say he \"removed from Reading to Lebanon at an early date in the history of the city.\" The 1850 and 1860 censuses find him in Bethel Township. "
            "He married Christine Arnold (1795–1875) on April 21, 1816, in Washington Township, Schuylkill County.\n\n"
            "Samuel is Elizabeth Greth's father on Luke's paternal Arnold path. Wave 4 also identifies him as the father of Mary Greth, wife of Ericus Joachim Hartman, on Luke's maternal Hartman path. "
            "He is one man, recorded once, and the fan chart can now pulse him as a shared ancestor who unites the two sides of the tree."
        ),
    )
    add_source_if_missing(samuel, "src-beers-1904")
    mark_must_read(samuel, "Unites Luke's paternal Arnold-Greth line and maternal Hartman-Greth line as one man.")

    christine = by_id["p-christine-arnold"]
    patch(
        christine,
        birth_date="1795",
        death_date="1875",
        headline="Arnold wife of Samuel Greth, now on both paternal and maternal paths",
        notes="Probable: attached as Elizabeth Greth's mother. Lived 1795–1875; married Samuel Greth April 21, 1816, Washington Township, Schuylkill County.",
        confidence_note="Probable: Wave 3 parent link; Wave 4 adds dates 1795–1875 and the 1816 marriage, but the Arnold parentage above Christine is not extended in this pass.",
    )
    append_story(
        christine,
        "Christine Arnold lived from 1795 to 1875. She married Samuel Greth on April 21, 1816, in Washington Township, Schuylkill County. Because Mary Greth is now linked as Samuel and Christine's daughter, Christine also stands on Luke's maternal Hartman path.",
    )

    mary_g = by_id["p-mary-greth"]
    patch(
        mary_g,
        story=(
            "Mary Greth was born on June 5, 1826, and died on February 11, 1878, in Lebanon, Pennsylvania. "
            "She was the wife of Ericus Joachim Hartman and the mother of Samuel A. Hartman.\n\n"
            "Wave 4 links Mary directly to the existing Samuel Greth and Christine Arnold already on Luke's paternal tree. "
            "Mary and Elizabeth Greth are sisters, and Samuel is a shared ancestor of both sides of the tree."
        ),
        headline="Lebanon Greth mother of Samuel Hartman, daughter of Samuel Greth and Christine Arnold",
    )

    polly = by_id["p-polly-arnold-steckbeck"]
    append_story(
        polly,
        "Wave 4 links Polly directly to the existing Peter Arnold (1794–1874) and Margaret Rebecca Arentz (1797–1860). She is no longer only an Arnold surname in the Steckbeck household; she is Peter's daughter, and through Peter a granddaughter of Hermanus Arnold and Catharine Allwein.",
    )

    george = by_id["p-george-adam-arentz"]
    patch(
        george,
        confidence="verified",
        confidence_note=None,
        headline="Bally Arentz, father of Elizabeth and of Catharine Aurentz by two wives",
        notes="Verified: 7 sources. First wife Margaret Mary Eck, 1805–1809. Second wife Maria Catharine Boyer. Father of Elizabeth (Eck) Arentz Allwein and of Catharine Aurentz.",
    )
    append_story(
        george,
        "Wave 4 treats George Adam as verified, with seven sources. After Margaret Mary Eck died in 1809, he married Maria Catharine Boyer. Their daughter Catharine Aurentz married Joseph Feyerer. George Adam is therefore a shared ancestor of Philip Allwein's second family and of the Hartman-Feyerer line.",
    )
    add_spouse(by_id, "p-george-adam-arentz", "p-maria-catharine-boyer")

    eric = by_id["p-ericus-hartman"]
    patch(eric, notes="PA Death Certificate #3459, died January 9, 1907, Lebanon County.")
    append_story(eric, "Pennsylvania death certificate #3459 records his death on January 9, 1907, in Lebanon County. Wave 4 identifies his parents as Michael Hartman III and Mary Magdalena Kemp.")
    add_source_if_missing(eric, "src-phmc-ericus-1907")
    add_fact(eric, fact("PA Death Certificate #3459, died January 9, 1907, Lebanon County.", "PHMC Pennsylvania death certificate index", None, "primary"))

    clara = by_id["p-clara-feyerer"]
    patch(
        clara,
        notes="Surname spelled Feyerer on Find a Grave and in the marriage index, Freyerer in the 1963 obituary transcription. PA Death Certificate #111778, died November 30, 1929, Lebanon. Find a Grave lists November 29, 1929. Parents Joseph Feyerer and Catharine Aurentz remain verified.",
        remainingMystery="Find a Grave lists Clara's death as November 29, 1929; the Wave 4 death-certificate citation gives November 30, 1929.",
    )
    append_story(clara, "Pennsylvania death certificate #111778 records Clara (Feyerer) Hartman's death in Lebanon. Wave 4 cites November 30, 1929; Find a Grave lists November 29. Her parents Joseph Feyerer and Catharine Aurentz are verified, and Catharine's own parents are now on the tree.")
    add_source_if_missing(clara, "src-phmc-clara-1929")
    add_fact(clara, fact("PA Death Certificate #111778, died November 30, 1929, Lebanon; Find a Grave lists November 29.", "PHMC Pennsylvania death certificate index", None, "primary"))

    mary_b = by_id["p-mary-balshai"]
    patch(mary_b, notes="PA Death Certificate #8326, died January 15, 1938, Lebanon.")
    append_story(mary_b, "Pennsylvania death certificate #8326 records Mary (Balshai) Onofrey's death on January 15, 1938, in Lebanon.")
    add_source_if_missing(mary_b, "src-phmc-balshai-1938")
    add_fact(mary_b, fact("PA Death Certificate #8326, died January 15, 1938, Lebanon.", "PHMC Pennsylvania death certificate index", None, "primary"))

    john_o = by_id["p-john-george-onofrey"]
    patch(
        john_o,
        notes="PA Death Certificate #64242, indexed John G Onufrey, died July 10, 1943, Lancaster. FamilySearch lists July 18, 1943. Likely identical to Joannes Onufreÿ L6WC-HT9, christened 1863 in Tulčík, Prešov, Slovakia. Castle Garden arrival of George Onofrey, 1884, SS Cephalonia, age 24, Hungary, is probable.",
        remainingMystery="FamilySearch lists death on July 18, 1943; the PHMC index lists July 10, 1943. The Tulčík christening and the 1884 Cephalonia arrival remain probable identifications.",
    )
    append_story(
        john_o,
        "Pennsylvania death certificate #64242 is indexed as John G Onufrey, died July 10, 1943, in Lancaster; FamilySearch lists July 18, 1943. He is likely identical to Joannes Onufreÿ (L6WC-HT9), christened in 1863 in Tulčík, Prešov, Slovakia, in the Slovakia Church and Synagogue Books. A Castle Garden arrival of George Onofrey in 1884 on the SS Cephalonia, age 24, from Hungary, is a probable match. Probable parents Michaël Onufreÿ and Elisabetha Peach of Tulčík are added with a yellow warning because FamilySearch attaches no sources.",
    )
    add_source_if_missing(john_o, "src-phmc-onofrey-1943")
    add_source_if_missing(john_o, "src-cephalonia-onofrey")
    add_fact(john_o, fact("PA Death Certificate #64242, indexed John G Onufrey, died July 10, 1943, Lancaster; FamilySearch lists July 18.", "PHMC Pennsylvania death certificate index", None, "primary"))
    add_fact(john_o, fact("Probable Castle Garden arrival: George Onofrey, 1884, SS Cephalonia, age 24, Hungary.", "Statue of Liberty & Ellis Island Foundation QVSJ-P6GR", "https://www.statueofliberty.org/arrival-details/?id=QVSJ-P6GR", "secondary"))

    david = by_id["p-david-steckbeck"]
    append_story(
        david,
        "The 1904 Biographical Annals call David Steckbeck \"one of the best and most prominent farmers of Lebanon county.\" Wave 4 adds his parents John (Johannes) Steckbeck and Elizabeth Strohm as verified.",
    )
    add_source_if_missing(david, "src-beers-1904")

    eliz_s = by_id["p-elizabeth-seifert"]
    append_story(
        eliz_s,
        "Wave 4 identifies her parents as Philip Seifert and Elizabeth Henrich, married June 14, 1812, at Goshenhoppen. Philip's parents Joseph S. Seyfert and Catharine Allwein (1755–1829) open a further Allwein collapse, because that Catharine is Hans Jacob's daughter.",
    )

    philip_s = by_id["p-philip-schmidt"]
    append_story(
        philip_s,
        "Wave 4 places his parents as the elder Philip Joseph Schmidt (1747–1808) and Maria Elizabeth Allwein, Hans Jacob's daughter. That marriage is another Allwein collapse on the Arnold-Schmidt path.",
    )

    for pid in ("p-conrad-falk", "p-josephus-bachstetter", "p-christian-schwob", "p-abraham-wolf",
                "p-james-throckmorton", "p-jane-throckmorton", "p-stephen-durbin-sr",
                "p-william-day-sr", "p-mary-sutton"):
        append_story(by_id[pid], "Wave 4 extends this line by one or more generations; see the newly linked parents.")


def update_gaps(data: dict) -> None:
    gaps = data.setdefault("gapsToConfirm", [])
    extras = [
        {
            "branch": "Maternal (Feyerer)",
            "question": "Was Joseph Feyerer born in 1815, as his St. Mary's stone says, or about 1822–1823, as the censuses and death record imply?",
            "context": "The gravestone gives January 21, 1815, and age 78 years, 11 months, 18 days. The 1870/1880 censuses and the January 8, 1894 death record for Joseph Feyner, age 71, point about seven years later.",
        },
        {
            "branch": "Paternal (Arnold)",
            "question": "Did Jacob Arnold or John Arnold host the Lebanon Catholic Masses before St. Mary's?",
            "context": "Rev. Adam Christ (1904), Egle/Rupp county history, and the parish history name Jacob Arnold. The 1904 Biographical Annals name John Arnold.",
        },
        {
            "branch": "Both (Greth)",
            "question": "Did Andreas Grett receive Pope Benedict XIV's blessing before the 1749 Phoenix crossing or in 1756?",
            "context": "The surviving petition says he was presently in Rome and going home shortly. A Bally church booklet dates a 1756 pilgrimage.",
        },
        {
            "branch": "Maternal (Onofrey)",
            "question": "Is John George Onofrey the same man as Joannes Onufreÿ, christened 1863 in Tulčík?",
            "context": "The Slovak church-book identity and the 1884 Cephalonia arrival are probable. Death dates also differ: July 10 versus July 18, 1943.",
        },
        {
            "branch": "Paternal (Throckmorton)",
            "question": "Did Job Throckmorton Jr. free enslaved people, given the 1825 Freehold runaway notice?",
            "context": "Wave 4 reports manumission. A New Jersey slavery record lists a Job Throckmorton of Freehold as enslaving a man named Tom who ran away in 1825.",
        },
        {
            "branch": "Maternal (Kovach)",
            "question": "Who were Joseph S. Kovach's parents in Slovakia?",
            "context": "The 1920 census says both parents were born in Slovakia. No names are attached in this record.",
        },
    ]
    existing = {gap["question"] for gap in gaps}
    for gap in extras:
        if gap["question"] not in existing:
            gaps.append(gap)
    data["gapsToConfirm"] = [
        gap for gap in gaps
        if gap["question"] != "Which of the two FamilySearch parent sets belongs to Jacob (James) Arentz?"
    ]
    data["gapsToConfirm"].append(
        {
            "branch": "Maternal (Arentz)",
            "question": "Does Johan Bernhard Arndt or competing father GTW9-XN9 belong to Jacob (James) Arentz?",
            "context": "Wave 4 imports Arndt and Decker as probable and leaves the competing FamilySearch father unimported.",
        }
    )


def update_places_and_timeline(data: dict) -> None:
    place_ids = {place["id"] for place in data["places"]}
    extras_p = [
        {
            "id": "pl-bally-museum",
            "name": "Most Blessed Sacrament Church, Bally",
            "region": "Berks County, Pennsylvania",
            "country": "United States",
            "lat": 40.401,
            "lng": -75.587,
            "yearStart": 1741,
            "yearEnd": None,
            "description": "The former St. Paul's Chapel of Goshenhoppen. The museum holds Andrew Gredt's surviving petition and blessing from Pope Benedict XIV.",
            "personIds": ["p-andreas-grett-jr"],
            "eventIds": [],
        },
        {
            "id": "pl-tulcik",
            "name": "Tulčík",
            "region": "Prešov",
            "country": "Slovakia",
            "lat": 49.087,
            "lng": 21.318,
            "yearStart": 1863,
            "yearEnd": None,
            "description": "Slovak village where Joannes Onufreÿ was christened in 1863, the probable church-book identity of John George Onofrey.",
            "personIds": ["p-john-george-onofrey", "p-michael-onufrey", "p-elisabetha-peach"],
            "eventIds": [],
        },
        {
            "id": "pl-freehold",
            "name": "Freehold",
            "region": "Monmouth County, New Jersey",
            "country": "United States",
            "lat": 40.260,
            "lng": -74.274,
            "yearStart": 1720,
            "yearEnd": 1839,
            "description": "Monmouth County seat and home of Job Throckmorton Sr. and Jr. Old Topanemus Cemetery is the burial place of Job Sr.",
            "personIds": ["p-job-throckmorton-jr", "p-job-throckmorton-sr", "p-mary-robinson"],
            "eventIds": [],
        },
        {
            "id": "pl-north-cornwall",
            "name": "North Cornwall Township",
            "region": "Lebanon County, Pennsylvania",
            "country": "United States",
            "lat": 40.308,
            "lng": -76.445,
            "yearStart": 1915,
            "yearEnd": 1960,
            "description": "Township where Joseph S. Kovach and Mary A. Gomboz lived by 1915–1920 and where Joseph died in 1960.",
            "personIds": ["p-joseph-kovach", "p-mary-gomboz"],
            "eventIds": [],
        },
    ]
    for place in extras_p:
        if place["id"] not in place_ids:
            data["places"].append(place)

    timeline_ids = {entry["id"] for entry in data["timeline"]}
    extras_t = [
        {
            "id": "tl-arnold-home-mass",
            "year": 1812,
            "dateDisplay": "until 1812",
            "category": "story",
            "title": "Lebanon Catholics worship in an Arnold home",
            "summary": "Rev. John Beschter held Mass in an Arnold family home in North Lebanon Township until 1812.",
            "narrative": ST_MARY,
            "personIds": ["p-hermanus-arnold", "p-john-arnold-1765", "p-conrad", "p-jacob-arentz", "p-peter-arnold", "p-moses-arnold"],
            "placeId": "pl-north-lebanon",
            "artifactIds": [],
            "sourceIds": ["src-st-marys-christ-1904", "src-beers-1904"],
        },
        {
            "id": "tl-st-marys-1814",
            "year": 1814,
            "dateDisplay": "Spring 1814",
            "category": "event",
            "title": "St. Mary's dedicated after four men clear the debt",
            "summary": "Herman Arnold, Conrad Allwein, Jacob Aurentz, and George Zweir removed the remaining church debt.",
            "narrative": "Before the spring 1814 dedication of St. Mary's in Lebanon, Herman Arnold, George Zweir, Jacob Aurentz, and Conrad Allwein removed the balance of the building debt. Wave 4 records that each paid $250 to clear the remaining £400.",
            "personIds": ["p-hermanus-arnold", "p-conrad", "p-jacob-arentz"],
            "placeId": "pl-lebanon",
            "artifactIds": [],
            "sourceIds": ["src-st-marys-christ-1904"],
        },
        {
            "id": "tl-henrik-ultonias-1905",
            "year": 1905,
            "dateDisplay": "March 21, 1905",
            "category": "event",
            "title": "Henrik Falk arrives on the SS Ultonia",
            "summary": "Henrik Falk reached Ellis Island from Fiume; Heinrich Falk, 18, stood on the next manifest line.",
            "narrative": "On March 21, 1905, Henrik Falk, age 42, arrived at Ellis Island on the SS Ultonia from Fiume, manifest T715-0546-310 line 2. Heinrich Falk, single, age 18, was on line 3. Anna Maria Czarth and the younger children followed separately.",
            "personIds": ["p-henrik-falk"],
            "placeId": "pl-ellis-island",
            "artifactIds": [],
            "sourceIds": ["src-ultonias-henrik", "src-ultonias-heinrich"],
        },
        {
            "id": "tl-gredt-papal",
            "year": 1749,
            "dateDisplay": "1749 or 1756",
            "category": "story",
            "title": "Andrew Gredt's papal blessing",
            "summary": "A surviving Benedict XIV petition for Andrew Gredt of Lotharingia is kept in the Bally church museum.",
            "narrative": "The petition asks Pope Benedict XIV to bless Andrew Gredt from Lotharingia, presently in Rome and going home shortly, together with his relatives and twenty-five named companions. Historians debate a date before the 1749 emigration or in 1756.",
            "personIds": ["p-andreas-grett-jr"],
            "placeId": "pl-bally-museum",
            "artifactIds": [],
            "sourceIds": ["src-gredt-papal-blessing"],
        },
        {
            "id": "tl-job-throckmorton-1777",
            "year": 1777,
            "dateDisplay": "May 27, 1777",
            "category": "event",
            "title": "Job Throckmorton Jr. enlists in the Monmouth militia",
            "summary": "On his sixteenth birthday he enlisted as a private in Captain Smock's company.",
            "narrative": "Job Throckmorton Jr. enlisted on May 27, 1777, in Captain Hendrick Smock's Company, 1st Monmouth Militia, and served through 1781. He later drew a pension in 1832.",
            "personIds": ["p-job-throckmorton-jr"],
            "placeId": "pl-freehold",
            "artifactIds": [],
            "sourceIds": ["src-job-throckmorton-military"],
        },
    ]
    for entry in extras_t:
        if entry["id"] not in timeline_ids:
            data["timeline"].append(entry)

    for entry in data["timeline"]:
        if entry["id"] == "tl-falk-1905":
            entry["dateDisplay"] = "March 21, 1905"
            entry["title"] = "Henrik Falk arrives at Ellis Island on the SS Ultonia"
            entry["summary"] = "Henrik reached Ellis Island from Fiume on March 21, 1905; Anna Maria and the younger children followed separately."
            entry["narrative"] = (
                "Henrik Falk arrived at Ellis Island on March 21, 1905, aboard the SS Ultonia from Fiume, "
                "manifest T715-0546-310 line 2. Heinrich Falk, age 18, was on line 3. Anna Maria Czarth and the younger children were not on that sailing."
            )
            entry["sourceIds"] = ["src-ultonias-henrik", "src-ultonias-heinrich", source_id("GMB6-FYW")]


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


def add_wave4_sources(data: dict) -> None:
    sources = [
        {
            "id": "src-ultonias-henrik",
            "title": "Ellis Island arrival: Henrik Falk, SS Ultonia, March 21, 1905",
            "url": "https://www.statueofliberty.org/arrival-details/?id=JF37-PPL",
            "type": "ship-list",
            "citation": "Statue of Liberty & Ellis Island Foundation, arrival JF37-PPL, Henrik Falk, SS Ultonia from Fiume, March 21, 1905, manifest T715-0546-310 line 2, age 42, married, Hungary/Magyar.",
        },
        {
            "id": "src-ultonias-heinrich",
            "title": "Ellis Island arrival: Heinrich Falk, SS Ultonia, March 21, 1905",
            "url": "https://www.statueofliberty.org/arrival-details/?id=JF37-PPG",
            "type": "ship-list",
            "citation": "Statue of Liberty & Ellis Island Foundation, arrival JF37-PPG, Heinrich Falk, single, age 18, SS Ultonia, March 21, 1905, line 3 of the same manifest.",
        },
        {
            "id": "src-cephalonia-onofrey",
            "title": "Castle Garden arrival: George Onofrey, SS Cephalonia, 1884",
            "url": "https://www.statueofliberty.org/arrival-details/?id=QVSJ-P6GR",
            "type": "ship-list",
            "citation": "Statue of Liberty & Ellis Island Foundation, arrival QVSJ-P6GR, George Onofrey, 1884, SS Cephalonia, age 24, Hungary. Treated as a probable match for John George Onofrey.",
        },
        {
            "id": "src-st-marys-christ-1904",
            "title": "Rev. Adam Christ, St. Mary's Catholic Church, Lebanon, 1904",
            "url": "https://ldsgenealogy.com/PA/St-Marys-Catholic-Church-Lebanon-Pa.htm",
            "type": "county-history",
            "citation": "Rev. Adam Christ, \"St. Mary's Catholic Church, Lebanon, Pa.,\" paper read before the Lebanon County Historical Society, February 19, 1904. Arnold home Masses until 1812; cornerstone October 25, 1812; dedication spring 1814; remaining debt removed by Herman Arnold, George Zweir, Jacob Aurentz, and Conrad Allwein.",
        },
        {
            "id": "src-gredt-papal-blessing",
            "title": "Andrew Gredt and the Blessing from Pope Benedict XIV",
            "url": "https://www.pa-roots.com/2025/08/14/andrew-gredt-and-the-blessing-from-pope-benedict-xiv/",
            "type": "church-record",
            "citation": "Transcription of the surviving petition and blessing certificate for Andrew Gredt from Lotharingia, held in the museum of Most Blessed Sacrament Church, Bally. Historians debate 1749 versus 1756.",
        },
        {
            "id": "src-job-throckmorton-military",
            "title": "Job Throckmorton Jr., Revolutionary War service and 1832 pension",
            "url": "https://www.findagrave.com/memorial/15040257/job-throckmorton",
            "type": "military",
            "citation": "Find a Grave memorial 15040257 and WikiTree Throckmorton-595: enlisted May 27, 1777, Capt. Hendrick Smock's Co., 1st Monmouth Militia; pension S764; DAR A115045.",
        },
        {
            "id": "src-phmc-kovach-1960",
            "title": "PHMC PA Death Certificate: Joseph S. Kovach, 1960, #094713",
            "url": None,
            "type": "death-index",
            "citation": "Pennsylvania Historical and Museum Commission, Pennsylvania death certificate #094713, Joseph S. Kovach, 1960.",
        },
        {
            "id": "src-phmc-gomboz-1953",
            "title": "PHMC PA Death Certificate: Mary A. Gomboz Kovach, 1953, #44176",
            "url": None,
            "type": "death-index",
            "citation": "Pennsylvania Historical and Museum Commission, Pennsylvania death certificate #44176, Mary A. Gomboz Kovach, 1953.",
        },
        {
            "id": "src-phmc-ericus-1907",
            "title": "PHMC PA Death Certificate: Ericus Joachim Hartman, 1907, #3459",
            "url": None,
            "type": "death-index",
            "citation": "Pennsylvania death certificate #3459, Ericus Joachim Hartman, died January 9, 1907, Lebanon County.",
        },
        {
            "id": "src-phmc-clara-1929",
            "title": "PHMC PA Death Certificate: Clara (Feyerer) Hartman, 1929, #111778",
            "url": None,
            "type": "death-index",
            "citation": "Pennsylvania death certificate #111778, Clara (Feyerer) Hartman, died November 30, 1929, Lebanon.",
        },
        {
            "id": "src-phmc-balshai-1938",
            "title": "PHMC PA Death Certificate: Mary (Balshai) Onofrey, 1938, #8326",
            "url": None,
            "type": "death-index",
            "citation": "Pennsylvania death certificate #8326, Mary (Balshai) Onofrey, died January 15, 1938, Lebanon.",
        },
        {
            "id": "src-phmc-onofrey-1943",
            "title": "PHMC PA Death Certificate: John G. Onufrey, 1943, #64242",
            "url": None,
            "type": "death-index",
            "citation": "Pennsylvania death certificate #64242, indexed John G Onufrey, died July 10, 1943, Lancaster. FamilySearch lists July 18, 1943.",
        },
        {
            "id": "src-ldn-kovach-1960",
            "title": "Lebanon Daily News, October 1960: Joseph S. Kovach",
            "url": "https://newspaperarchive.com/lebanon-daily-news-oct-25-1960-p-1/",
            "type": "obituary",
            "citation": "Lebanon Daily News, October 25, 1960: Joseph S. Kovach of Rex Avenue near Broad Street, Requiem at SS. Cyril and Methodius, burial Holy Cross Cemetery.",
        },
        {
            "id": "src-fg-kovach",
            "title": "Find a Grave: Joseph S. Kovach, memorial 69862887",
            "url": "https://www.findagrave.com/memorial/69862887",
            "type": "grave-memorial",
            "citation": "Find a Grave memorial 69862887, Joseph S. Kovach, Holy Cross Cemetery, Lebanon.",
        },
        {
            "id": "src-fg-gomboz",
            "title": "Find a Grave: Mary A. Gomboz Kovach, memorial 214911511",
            "url": "https://www.findagrave.com/memorial/214911511",
            "type": "grave-memorial",
            "citation": "Find a Grave memorial 214911511, Mary A. Gomboz Kovach.",
        },
        {
            "id": "src-fg-feyerer",
            "title": "Find a Grave: Joseph Feyerer, memorial 60608125",
            "url": "https://www.findagrave.com/memorial/60608125",
            "type": "grave-memorial",
            "citation": "Find a Grave memorial 60608125, Joseph Feyerer, St. Mary's Cemetery, Lebanon. Inscription: Born Jan. 21, 1815, Died Jan. 8, 1894, Aged 78 Years, 11 Mos., 18 Days.",
        },
    ]
    for source in sources:
        add_source(data, source)


def main() -> None:
    data = json.loads(DATASET.read_text())
    by_id = {person["id"]: person for person in data["people"]}
    original_ids = set(by_id)
    if len(original_ids) != 177:
        raise SystemExit(f"Expected 177 existing people, found {len(original_ids)}")

    add_wave4_sources(data)

    for person in new_people():
        pid = person.pop("pid")
        if pid:
            ensure_source(data, pid, person["name"])
        if person["id"] in by_id:
            raise SystemExit(f"Duplicate new id {person['id']}")
        data["people"].append(person)
        by_id[person["id"]] = person

    update_existing(by_id, data)

    for child, father, mother in LINKS:
        if child not in by_id:
            raise SystemExit(f"Missing child {child}")
        if father and father not in by_id:
            raise SystemExit(f"Missing father {father}")
        if mother and mother not in by_id:
            raise SystemExit(f"Missing mother {mother}")
        link_parents(by_id, child, father, mother)

    add_spouse(by_id, "p-george-adam-arentz", "p-margaret-eck")
    add_spouse(by_id, "p-george-adam-arentz", "p-maria-catharine-boyer")
    add_spouse(by_id, "p-samuel-greth", "p-christine-arnold")
    add_spouse(by_id, "p-peter-arnold", "p-margaret-arentz")
    add_spouse(by_id, "p-hermanus-arnold", "p-catharine-allwein-arnold")
    add_spouse(by_id, "p-hansjacob", "p-katrina")

    missing_original = original_ids - {person["id"] for person in data["people"]}
    if missing_original:
        raise SystemExit(f"Lost original IDs: {sorted(missing_original)}")

    recompute_ahnentafel(data)
    update_gaps(data)
    update_places_and_timeline(data)

    data["generatedFrom"] = (
        "Saved research transcript of public-archive genealogy research (December 23, 2026), "
        "Wave 1 primary-source scans and citations (December 23, 2026), Wave 2 verified census, "
        "vital-record, and FamilySearch discoveries (December 23, 2026), Wave 3 FamilySearch "
        "ancestor expansion across generations 5–12 (December 23, 2026), Wave 4 genealogy sweep "
        "with ship manifests, Pennsylvania death certificates, St. Mary's founding story, and "
        "further pedigree collapses (December 23, 2026), and public-domain historical images."
    )
    data["ahnentafelNote"] = (
        "ahnenNumber is the primary Ahnentafel number. Shared ancestors occupy every position listed in ahnenNumbers. "
        "Philip Allwein, Conrad Allwein, Catharine Weibel, Hans Jacob Allwein, and Catharina remain on both Allwein lines. "
        "Wave 3 adds further collapses: Jacob Arnold and Catharine Wolf; Hermanus Arnold and Catharine Allwein; "
        "Catharine Allwein as Conrad's daughter; and Jacob Egg as father of both Anna Maria Eck and Johannes Eck. "
        "Wave 4 adds: Samuel Greth and Christine Arnold as parents of both Elizabeth Greth and Mary Greth; "
        "Peter Arnold and Margaret Rebecca Arentz as parents of Polly Arnold; Peter as son of Hermanus and Catharine Allwein; "
        "George Adam Arentz as father of both Elizabeth Arentz Allwein and Catharine Aurentz; "
        "Job Throckmorton Sr. as father of both Job Jr. and Daniel; "
        "and Hans Jacob Allwein as father of Catharine Allwein (Seyfert) and Maria Elizabeth Allwein (Schmidt)."
    )

    DATASET.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    rebuild_stories(data)
    print(f"Wrote {len(data['people'])} people")


if __name__ == "__main__":
    main()
