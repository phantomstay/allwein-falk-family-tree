#!/usr/bin/env python3
"""Apply Wave 3 FamilySearch discoveries to public/data/dataset.json."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "public" / "data" / "dataset.json"
STORIES = ROOT / "public" / "data" / "ancestor-stories.json"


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


def fact(text: str, pid: str, certainty: str = "secondary") -> dict:
    return {
        "fact": text,
        "source": f"FamilySearch {pid}",
        "url": fs_url(pid),
        "certainty": certainty,
    }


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
    pid: str,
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
) -> dict:
    sid = source_id(pid)
    sources = [sid] + (extra_sources or [])
    events = []
    birth_event = event(birth_date, birth_place, "Birth", f"Born {birth_date}." if birth_date else "Birth recorded.", [sid])
    death_event = event(death_date, death_place, "Death", f"Died {death_date}." if death_date else "Death recorded.", [sid])
    if birth_date and birth_event:
        events.append(birth_event)
    if extra_events:
        events.extend(extra_events)
    if death_date and death_event:
        events.append(death_event)
    facts = [fact(f"FamilySearch profile {pid} is the Wave 3 index for {name}.", pid)]
    if extra_facts:
        facts.extend(extra_facts)
    return {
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
            "citation": f"FamilySearch Family Tree, person {pid}, {name}. Wave 3 research pass, December 23, 2026.",
        }
    )
    return sid


def add_source_if_missing(person: dict, sid: str) -> None:
    if sid not in person["sourceIds"]:
        person["sourceIds"].append(sid)


def patch(person: dict, **fields) -> None:
    for key, value in fields.items():
        person[key] = value
    if "story" in fields and "bio" not in fields:
        person["bio"] = fields["story"]
    if "bio" in fields and "story" not in fields:
        person["story"] = fields["bio"]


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
        if len(numbers) > 1:
            note = person.get("notes") or ""
            label = "Ahnentafel " + ", ".join(str(n) for n in numbers)
            if "Ahnentafel" not in note:
                person["notes"] = (note + " " if note else "") + f"Occupies {label} because of pedigree collapse."


def new_people() -> list[dict]:
    P = person_record
    people: list[dict] = []

    def add(**kwargs):
        people.append(P(**kwargs))

    # Batch 1
    add(id="p-john-george-onofrey", name="John George Onofrey", pid="9Z3S-DHY", branch="maternal-hartman",
        confidence="verified", birth_date="July 3, 1863", birth_place="Austria", death_date="July 18, 1943",
        death_place="Lancaster, Pennsylvania",
        headline="Austrian immigrant who settled in Pennsylvania and fathered Helen C. Onofrey",
        story="John George Onofrey was born on July 3, 1863, in Austria, and died on July 18, 1943, in Lancaster, Pennsylvania. FamilySearch records his immigration in 1881 or 1885. He married Mary Carolyn Balshai on July 21, 1887, in Northampton, Pennsylvania, and they were the parents of Helen C. Onofrey, Luke's maternal great-grandmother.\n\nHis household belongs to the late-nineteenth-century Austrian Catholic migration into eastern Pennsylvania mill and parish towns. The verified parent link places Helen's Onofrey family on that immigrant road rather than as an undocumented Lebanon surname.",
        extra_facts=[fact("Born July 3, 1863, in Austria; died July 18, 1943, in Lancaster, Pennsylvania; immigrated 1881/1885; married Mary Carolyn Balshai on July 21, 1887, in Northampton, Pennsylvania.", "9Z3S-DHY")])
    add(id="p-mary-balshai", name="Mary Carolyn Balshai", pid="9Z3S-DHB", branch="maternal-hartman",
        confidence="verified", maiden="Balshai", birth_date="1864", birth_place="Austria", death_date="1938",
        death_place="Lebanon, Pennsylvania",
        headline="Austrian-born mother of Helen Onofrey, later of Lebanon",
        story="Mary Carolyn Balshai was born in 1864 in Austria and died in 1938 in Lebanon, Pennsylvania. FamilySearch places her immigration between 1885 and 1890. She married John George Onofrey on July 21, 1887, in Northampton, Pennsylvania, and was the mother of Helen C. Onofrey.\n\nHer later residence in Lebanon ties the Onofrey household to the same city where Helen married Guy Aloysius Hartman in 1929.",
        extra_facts=[fact("Born 1864 in Austria; died 1938 in Lebanon, Pennsylvania; immigrated 1885–1890; married John George Onofrey on July 21, 1887.", "9Z3S-DHB")])
    add(id="p-michael-snyder", name="Michael B. Snyder", pid="966Q-HDT", branch="paternal",
        confidence="verified", birth_date="April 24, 1851", birth_place="Pennsylvania", death_date="May 27, 1940",
        death_place="Lebanon County, Pennsylvania",
        headline="North Lebanon farmer and father of William John Snyder",
        story="Michael B. Snyder was born on April 24, 1851, in Pennsylvania, and died on May 27, 1940. He farmed in North Lebanon Township and was the father of William John Snyder, who married Anna Elizabeth Seyfert in 1900.\n\nThe verified parent link closes a long-standing Snyder brick wall: William's 1952 death certificate and the surrounding censuses now sit behind a named North Lebanon farming household rather than an unknown couple.",
        extra_facts=[fact("Born April 24, 1851, in Pennsylvania; died May 27, 1940; North Lebanon farmer and father of William John Snyder.", "966Q-HDT")])
    add(id="p-kate-smith", name="Kate Alice Smith", pid="966Q-HDB", branch="paternal",
        confidence="verified", maiden="Smith", birth_date="February 24, 1860", birth_place="Pennsylvania",
        death_date="August 24, 1902", death_place="Lebanon, Pennsylvania",
        headline="Lebanon mother of William John Snyder, who died in 1902",
        story="Kate Alice Smith was born on February 24, 1860, and died on August 24, 1902, in Lebanon, Pennsylvania. She was the wife of Michael B. Snyder and the mother of William John Snyder.\n\nShe died when William was twenty-two, two years after his marriage to Anna Elizabeth Seyfert. Her dates give the Snyder household a documented mother as well as a farmer father.",
        extra_facts=[fact("Born February 24, 1860; died August 24, 1902, in Lebanon; wife of Michael B. Snyder and mother of William John Snyder.", "966Q-HDB")])
    add(id="p-joseph-snyder", name="Joseph Snyder", pid="L51X-NXB", branch="paternal",
        confidence="probable", birth_date="March 11, 1811", birth_place="Germany", death_date="September 3, 1901",
        death_place="Lebanon, Pennsylvania",
        headline="German-born Snyder grandfather, linked as probable rather than proven",
        story="Joseph Snyder was born on March 11, 1811, in Germany, and died on September 3, 1901, in Lebanon, Pennsylvania. FamilySearch places him as the father of Michael B. Snyder and the husband of Elizabeth Seifert.\n\nThat grandparent link is marked probable. The German birth and Lebanon death are recorded, but the parent-child chain still needs a primary baptism, census, or probate image before it can be treated as verified.",
        confidence_note="Probable: FamilySearch attaches Joseph Snyder as Michael B. Snyder's father, but the Wave 3 pass did not treat the grandparent link as fully verified.",
        mystery="A Lebanon baptism, census household, or probate file is still needed to prove that Joseph Snyder and Elizabeth Seifert were Michael B. Snyder's parents.")
    add(id="p-elizabeth-seifert", name="Elizabeth Seifert", pid="L51X-VKN", branch="paternal",
        confidence="probable", maiden="Seifert", birth_date="November 27, 1815", birth_place="Pennsylvania",
        death_date="December 19, 1892", death_place="Lebanon, Pennsylvania",
        headline="Pennsylvania Seifert wife of Joseph Snyder, with a Lebanon will lead",
        story="Elizabeth Seifert was born on November 27, 1815, in Pennsylvania, and died on December 19, 1892, in Lebanon. She is recorded as the wife of Joseph Snyder. A Lebanon County will of Phillip Seyfert, 1862, Will Book C-D, page 112, is cited as a Seifert/Seyfert lead in this family circle.\n\nHer link as Michael B. Snyder's mother remains probable. The shared Seifert/Seyfert surname is a research clue, not yet a proven identity with Luke's verified Seyfert line.",
        confidence_note="Probable: attached as Michael B. Snyder's mother. The 1862 Phillip Seyfert will is a surname lead, not a proven identity with John Joseph Seyfert's family.",
        extra_facts=[fact("Linked to Phillip Seyfert's 1862 Lebanon will, Vol. C-D, p. 112.", "L51X-VKN")])
    add(id="p-moses-steckbeck", name="Moses Steckbeck", pid="LHZP-QF4", branch="paternal-arnold",
        confidence="verified", birth_date="August 2, 1839", birth_place="Pennsylvania", death_date="June 7, 1912",
        death_place="Lebanon County, Pennsylvania",
        headline="North Lebanon Steckbeck father of Elizabeth 'Lizzie' Arnold",
        story="Moses Steckbeck was born on August 2, 1839, in Pennsylvania, and died on June 7, 1912. He and Harriet Glick were the parents of Elizabeth M. 'Lizzie' Steckbeck, who married William J. Arnold in 1888.\n\nThe 1904 Biographical Annals already named Moses and Harriet as Lizzie's parents. Wave 3 adds Moses's own dates and FamilySearch identity, so the Steckbeck line is no longer only a sentence in a son-in-law's biography.",
        extra_facts=[fact("Born August 2, 1839, in Pennsylvania; died June 7, 1912; father of Elizabeth M. Steckbeck Arnold.", "LHZP-QF4")])
    add(id="p-harriet-glick", name="Harriet (Herrietta) Glick", pid="LH8D-LRN", branch="paternal-arnold",
        confidence="verified", maiden="Glick", birth_date="April 9, 1843", birth_place="Lebanon, Pennsylvania",
        death_date="May 4, 1907", death_place="Lebanon County, Pennsylvania",
        headline="Christened at Zion Lutheran in Jonestown, mother of Lizzie Steckbeck",
        story="Harriet, also recorded as Herrietta, Glick was born on April 9, 1843, in Lebanon County and died on May 4, 1907. She was christened on May 28, 1843, at Zion Evangelical Lutheran Church in Jonestown. She married Moses Steckbeck and was the mother of Elizabeth M. Steckbeck.\n\nHer christening is a church-book fact. The later question of her parents is less tidy, because FamilySearch also shows duplicate sibling entries and a recorded marriage of Peter Glick and Elizabeth Webbert in June 1844, after Harriet's May 1843 christening.",
        extra_facts=[fact("Born April 9, 1843; christened May 28, 1843, at Zion Evangelical Lutheran, Jonestown; died May 4, 1907.", "LH8D-LRN")])
    add(id="p-david-steckbeck", name="David Steckbeck", pid="KC59-NJR", branch="paternal-arnold",
        confidence="probable", birth_date="December 14, 1811", birth_place="Pennsylvania", death_date="November 7, 1895",
        headline="Probable Steckbeck grandfather of Lizzie Arnold",
        story="David Steckbeck was born on December 14, 1811, and died on November 7, 1895. FamilySearch places him as the husband of Margaret Mary 'Polly' Arnold and the father of Moses Steckbeck.\n\nThe grandparent link is probable. The dates are recorded, but the Wave 3 instruction is to keep a yellow warning until a primary household or church record locks David and Polly as Moses's parents.",
        confidence_note="Probable: FamilySearch attaches David Steckbeck as Moses Steckbeck's father; the grandparent link is not fully verified.")
    add(id="p-polly-arnold-steckbeck", name="Margaret Mary \"Polly\" Arnold", pid="KNSX-DM7", branch="paternal-arnold",
        confidence="probable", maiden="Arnold", birth_date="May 22, 1817", death_date="August 5, 1902",
        headline="Polly Arnold of the Steckbeck household, Find a Grave 14657235",
        story="Margaret Mary 'Polly' Arnold was born on May 22, 1817, and died on August 5, 1902. Find a Grave memorial 14657235 is cited for her. She is recorded as David Steckbeck's wife and as Moses Steckbeck's mother.\n\nLike David's link, hers is probable. The Arnold surname places her in the same Lebanon County Catholic naming world as Moses Arnold's wife Sarah, but this record does not claim they are the same Arnold branch.",
        confidence_note="Probable: attached as Moses Steckbeck's mother. Find a Grave 14657235 supports the person, not yet the fully verified parent link.",
        extra_facts=[fact("Find a Grave memorial 14657235.", "KNSX-DM7")])
    add(id="p-peter-glick", name="Peter Glick (Klick)", pid="LHXG-S5G", branch="paternal-arnold",
        confidence="probable", birth_date="June 5, 1801", birth_place="Bethel Township, Pennsylvania",
        death_date="February 18, 1887", death_place="Schuylkill County, Pennsylvania",
        headline="Bethel Township Glick, with a christening-versus-marriage date conflict",
        story="Peter Glick, also written Klick, was born on June 5, 1801, in Bethel Township, and died on February 18, 1887, in Schuylkill County. FamilySearch places him as Harriet Glick's father, with Elizabeth Webbert as her mother.\n\nA yellow warning stays on this couple. Harriet was christened in May 1843, while Peter and Elizabeth's recorded marriage is June 2, 1844, and FamilySearch also shows duplicate sibling entries. The people are plausible; the parent link is not clean enough to mark verified.",
        confidence_note="Probable and conflicted: Harriet Glick was christened May 28, 1843, but Peter Glick and Elizabeth Webbert's recorded marriage is June 2, 1844. FamilySearch also shows duplicate sibling entries.")
    add(id="p-elizabeth-webbert", name="Elizabeth Webbert", pid="LZK8-BXD", branch="paternal-arnold",
        confidence="probable", maiden="Webbert", birth_date="April 28, 1801", death_date="April 5, 1889",
        death_place="Lebanon, Pennsylvania",
        headline="Zoar Lutheran Webbert wife, flagged for the 1843/1844 date conflict",
        story="Elizabeth Webbert was born on April 28, 1801, and died on April 5, 1889, in Lebanon. She is associated with Zoar Lutheran and is recorded as Peter Glick's wife.\n\nThe same yellow warning applies to her as to Peter: Harriet's 1843 christening sits a year before the recorded 1844 marriage, and the FamilySearch sibling list is duplicated. The link remains probable.",
        confidence_note="Probable and conflicted: recorded marriage to Peter Glick on June 2, 1844, after daughter Harriet's May 1843 christening; duplicate sibling entries on FamilySearch.")
    add(id="p-ericus-hartman", name="Ericus Joachim Hartman", pid="KLLV-FFL", branch="maternal-hartman",
        confidence="verified", birth_date="August 9, 1821", birth_place="Reading, Pennsylvania",
        death_date="January 9, 1907", death_place="Lebanon, Pennsylvania",
        headline="Reading-born Hartman, baptized at St. Peter's, father of Samuel A. Hartman",
        story="Ericus Joachim Hartman was born on August 9, 1821, in Reading, Pennsylvania, and died on January 9, 1907, in Lebanon. He was baptized on September 9, 1821, at St. Peter's Roman Catholic Church. He and Mary Greth were the parents of Samuel A. Hartman.\n\nThe baptism gives the Hartman line a Berks County Catholic starting point before the family appears in Lebanon parish and death records.",
        extra_facts=[fact("Born August 9, 1821, in Reading; baptized September 9, 1821, at St. Peter's Roman Catholic Church; died January 9, 1907, in Lebanon.", "KLLV-FFL")])
    add(id="p-mary-greth", name="Mary Greth", pid="L6P9-W5K", branch="maternal-hartman",
        confidence="verified", maiden="Greth", birth_date="June 5, 1826", death_date="February 11, 1878",
        death_place="Lebanon, Pennsylvania",
        headline="Lebanon Greth mother of Samuel Hartman",
        story="Mary Greth was born on June 5, 1826, and died on February 11, 1878, in Lebanon, Pennsylvania. She was the wife of Ericus Joachim Hartman and the mother of Samuel A. Hartman.\n\nThe Greth surname later reappears on Isabella Arnold's mother's side, a reminder that Lebanon's Catholic families repeatedly married inside a small parish circle.",
        extra_facts=[fact("Born June 5, 1826; died February 11, 1878, in Lebanon; mother of Samuel A. Hartman.", "L6P9-W5K")])
    add(id="p-joseph-feyerer", name="Joseph Feyerer", pid="L55W-X37", branch="maternal-hartman",
        confidence="verified", birth_date="January 21, 1815", birth_place="Bavaria", death_date="January 8, 1894",
        death_place="Lebanon, Pennsylvania",
        headline="Bavarian stone cutter who fathered Clara Feyerer in Lebanon",
        story="Joseph Feyerer was born on January 21, 1815, in Bavaria, and died on January 8, 1894, in Lebanon, Pennsylvania. He worked as a stone cutter. He and Catharine Aurentz were the parents of Clara Feyerer, who married Samuel A. Hartman in 1878.\n\nClara's earlier mystery asked whether this Bavarian couple were indeed her parents. Wave 3 marks that parent link verified.",
        extra_facts=[fact("Born January 21, 1815, in Bavaria; died January 8, 1894, in Lebanon; stone cutter; father of Clara Feyerer.", "L55W-X37")])
    add(id="p-catharine-aurentz", name="Catharine Aurentz", pid="L55W-XKD", branch="maternal-hartman",
        confidence="verified", maiden="Aurentz", birth_date="May 4, 1820", birth_place="Lebanon, Pennsylvania",
        death_date="December 26, 1891", death_place="Lebanon, Pennsylvania",
        headline="Lebanon-born Aurentz wife of Bavarian stone cutter Joseph Feyerer",
        story="Catharine Aurentz was born on May 4, 1820, in Lebanon, and died on December 26, 1891. She married Joseph Feyerer and was the mother of Clara Feyerer Hartman.\n\nHer Lebanon birth beside Joseph's Bavarian origin is the familiar pattern of this tree: an immigrant craftsman marrying into a county Catholic family.",
        extra_facts=[fact("Born May 4, 1820, in Lebanon; died December 26, 1891; mother of Clara Feyerer.", "L55W-XKD")])

    # Falk / Czarth
    add(id="p-franz-falk", name="Franz Falk", pid="KCZ8-2WB", branch="maternal",
        confidence="verified", birth_date="August 1, 1819", birth_place="Tófű / Egyházaskozár, Baranya, Hungary",
        headline="Baranya Falk father of immigrant Henrik Falk",
        story="Franz Falk was born on August 1, 1819, at Tófű / Egyházaskozár in Baranya, Hungary. FamilySearch attaches ten sources to his profile. He and Elisabeth Maiszinger were the parents of Henrik Falk, who married Anna Maria Czarth in Csikóstőttős in 1885.\n\nThe verified parent link answers the earlier open question of Henrik's parents and keeps the Falk line inside the German-Catholic villages of Baranya.",
        extra_facts=[fact("Born August 1, 1819, at Tófű / Egyházaskozár, Baranya; 10 sources; father of Henrik Falk.", "KCZ8-2WB")])
    add(id="p-elisabeth-maiszinger", name="Elisabeth Maiszinger", pid="KJWX-CPS", branch="maternal",
        confidence="verified", maiden="Maiszinger", birth_place="Csikóstőttős, Baranya, Hungary",
        death_date="December 17, 1900", death_place="Csikóstőttős, Baranya, Hungary",
        headline="Csikóstőttős mother of Henrik Falk, with a possible duplicate parent set",
        story="Elisabeth Maiszinger was christened at Csikóstőttős and died there on December 17, 1900. FamilySearch attaches nine sources and names her as Henrik Falk's mother, wife of Franz Falk.\n\nHer own person is verified. A research note remains: her FamilySearch page may carry a duplicate parent set, so the next generation above her is kept probable.",
        notes="Verified as Henrik Falk's mother. FamilySearch may show a duplicate parent set on her page; her parents remain probable.",
        extra_facts=[fact("Christened at Csikóstőttős; died December 17, 1900, at Csikóstőttős; 9 sources; possible duplicate parent set.", "KJWX-CPS")])
    add(id="p-nick-zarth", name="Nick (Nikolaus) Zarth", pid="LHZL-RNC", branch="maternal",
        confidence="verified", birth_date="September 2, 1839", birth_place="Felsőnána, Tolna, Hungary",
        death_date="April 25, 1898", death_place="Csikóstőttős, Baranya, Hungary",
        headline="Tolna-born Zarth father of Anna Maria Czarth",
        story="Nick, or Nikolaus, Zarth was born on September 2, 1839, at Felsőnána in Tolna County, and died on April 25, 1898, at Csikóstőttős. He was the father of Anna Maria Czarth, wife of Henrik Falk.\n\nThe 1917 Lebanon marriage of János Falk spelled the mother's surname Zarht. Nikolaus's verified profile keeps the Czarth/Zarth/Zarht spellings on one man.",
        extra_facts=[fact("Born September 2, 1839, at Felsőnána, Tolna; died April 25, 1898, at Csikóstőttős; father of Anna Maria Czarth.", "LHZL-RNC")])
    add(id="p-barbara-lenla", name="Barbara Lenla (Lemle / Lamle)", pid="LHZL-RVC", branch="maternal",
        confidence="probable", maiden="Lenla", birth_date="August 14, 1843",
        birth_place="Kapos-Szekcső, Baranya, Hungary",
        headline="Baranya mother of Anna Maria Czarth, surname variously Lenla, Lemle, or Lamle",
        story="Barbara Lenla, also written Lemle or Lamle, was born on August 14, 1843, at Kapos-Szekcső in Baranya. FamilySearch names her as Nick Zarth's wife and Anna Maria Czarth's mother.\n\nThe person is plausible and closely tied to the verified father, but the Wave 3 pass marks her probable because of the shifting surname and the thinner source trail.",
        confidence_note="Probable: surname appears as Lenla, Lemle, and Lamle; attached as Anna Maria Czarth's mother.")
    add(id="p-conrad-falk", name="Conrad Falk", pid="KJWX-CSY", branch="maternal", confidence="probable",
        birth_date="1783", death_date="1831", birth_place="Baranya, Hungary",
        headline="Probable Baranya grandfather of Henrik Falk",
        story="Conrad Falk lived from 1783 to 1831. FamilySearch places him as Franz Falk's father and as the husband of Anna Maria Bickelhaupt, married in 1800 at Egyházaskozár.\n\nThis generation is marked probable. The marriage place fits the later Falk villages, but the link is not treated as fully verified.",
        confidence_note="Probable: Generation 8 Falk link above verified Franz Falk.")
    add(id="p-anna-maria-bickelhaupt", name="Anna Maria Bickelhaupt", pid="G78J-TQL", branch="maternal",
        confidence="probable", maiden="Bickelhaupt", birth_date="1782", death_date="1845",
        headline="Married Conrad Falk in 1800 at Egyházaskozár",
        story="Anna Maria Bickelhaupt lived from 1782 to 1845. She married Conrad Falk in 1800 at Egyházaskozár and is placed as Franz Falk's mother.\n\nThe link is probable, with a yellow warning, until the Egyházaskozár church books are read as images.",
        confidence_note="Probable: Generation 8 Falk link; marriage 1800 at Egyházaskozár is indexed, not independently verified here.")
    add(id="p-philipp-meisinger", name="Philipp Meisinger", pid="LH7G-4BP", branch="maternal",
        confidence="probable", birth_date="1799",
        headline="Probable father of Elisabeth Maiszinger",
        story="Philipp Meisinger was born in 1799. FamilySearch places him as Elisabeth Maiszinger's father, with Anna Maria Szemelroth as her mother.\n\nBecause Elisabeth's page may carry a duplicate parent set, Philipp remains probable.",
        confidence_note="Probable: Generation 8 Maiszinger/Meisinger link; Elisabeth Maiszinger's page may show a duplicate parent set.")
    add(id="p-anna-maria-szemelroth", name="Anna Maria Szemelroth", pid="LH7G-4TF", branch="maternal",
        confidence="probable", maiden="Szemelroth", birth_date="1796",
        headline="Probable mother of Elisabeth Maiszinger",
        story="Anna Maria Szemelroth was born in 1796. She is placed as Philipp Meisinger's wife and Elisabeth Maiszinger's mother.\n\nThe same probable warning applies: the next generation is indexed, not locked by a read parish image in this archive.",
        confidence_note="Probable: Generation 8 Maiszinger link.")
    add(id="p-jakab-czart", name="Jakab Czart", pid="L644-TXF", branch="maternal", confidence="probable",
        birth_date="1807", death_date="1858",
        headline="Probable father of Nikolaus Zarth",
        story="Jakab Czart lived from 1807 to 1858. He married Eva Regina Engel in 1828 at Felsőnána and is placed as Nikolaus Zarth's father.\n\nThe Tolna marriage place matches Nikolaus's 1839 birthplace, but the parent link is still probable.",
        confidence_note="Probable: Generation 8 Zarth/Czart link.")
    add(id="p-eva-engel", name="Eva Regina Engel", pid="L644-TKF", branch="maternal", confidence="probable",
        maiden="Engel", birth_date="1806", death_date="1858",
        headline="Married Jakab Czart in 1828 at Felsőnána",
        story="Eva Regina Engel lived from 1806 to 1858. She married Jakab Czart in 1828 at Felsőnána and is placed as Nikolaus Zarth's mother.\n\nThe link is probable and carries a yellow warning.",
        confidence_note="Probable: Generation 8 Zarth link.")
    add(id="p-johannes-lamle", name="Johannes Lamle", pid="26L8-XNK", branch="maternal", confidence="probable",
        birth_date="1818", death_date="1895",
        headline="Probable father of Barbara Lenla / Lamle",
        story="Johannes Lamle lived from 1818 to 1895. FamilySearch places him as Barbara Lenla's father, with Catarina Muller as her mother.\n\nBecause Barbara herself is probable, this further generation stays probable as well.",
        confidence_note="Probable: Generation 8 Lamle link above probable Barbara Lenla.")
    add(id="p-catarina-muller", name="Catarina Muller", pid="26L8-XKS", branch="maternal", confidence="probable",
        maiden="Muller", birth_date="1819", death_date="1900",
        headline="Probable mother of Barbara Lenla / Lamle",
        story="Catarina Muller lived from 1819 to 1900. She is placed as Johannes Lamle's wife and Barbara Lenla's mother.\n\nThe link is probable.",
        confidence_note="Probable: Generation 8 Lamle link.")

    # Day / Durbin
    add(id="p-hiram-day", name="Hiram Day", pid="LZMM-BL1", branch="paternal", confidence="verified",
        birth_date="December 18, 1814", birth_place="Morris Township, Pennsylvania",
        death_date="January 31, 1893", death_place="Richhill Township, Greene County, Pennsylvania",
        headline="Greene County Day father of William Albert Day",
        story="Hiram Day was born on December 18, 1814, in Morris Township, and died on January 31, 1893, in Richhill Township, Greene County. He was the father of William Albert Day, Dora Ethel Day's father.\n\nThe verified link keeps the Day line in the same Richhill township where Dora was born in 1876.",
        extra_facts=[fact("Born December 18, 1814, Morris Township; died January 31, 1893, Richhill Township; father of William Albert Day.", "LZMM-BL1")])
    add(id="p-mary-ellen-thompson", name="Mary Ellen Thompson", pid="LZM9-PX8", branch="paternal",
        confidence="probable", maiden="Thompson", birth_date="October 12, 1819", death_date="March 14, 1863",
        death_place="Greene County, Pennsylvania",
        headline="Hiram Day's wife, a Thompson dead end in Greene County",
        story="Mary Ellen Thompson was born on October 12, 1819, and died on March 14, 1863, in Greene County. She is placed as Hiram Day's wife and William Albert Day's mother.\n\nThe link is probable, and her own parents are a dead end in the Wave 3 record.",
        confidence_note="Probable: attached as William Albert Day's mother. Her parents are a dead end.",
        mystery="Mary Ellen Thompson's parents have not been identified.")
    add(id="p-stephen-durbin-jr", name="Stephen Durbin Jr.", pid="KHCS-Q77", branch="paternal",
        confidence="verified", birth_date="about 1830", death_date="March 18, 1857",
        death_place="Waynesburg, Pennsylvania",
        headline="Waynesburg Durbin father of Mary L. Durbin",
        story="Stephen Durbin Jr. was born about 1830 and died on March 18, 1857, in Waynesburg, Pennsylvania. He was the father of Mary L. Durbin, who married William Albert Day in 1874.\n\nHe died when Mary was about a year old. His widow Nancy later remarried.",
        extra_facts=[fact("Died March 18, 1857, in Waynesburg; father of Mary L. Durbin.", "KHCS-Q77")])
    add(id="p-nancy-throckmorton", name="Nancy J. Throckmorton", pid="KD1F-4HJ", branch="paternal",
        confidence="verified", maiden="Throckmorton", birth_date="June 27, 1832",
        birth_place="Rogersville, Pennsylvania", death_date="December 2, 1926",
        death_place="Richhill Township, Greene County, Pennsylvania",
        headline="Widowed in 1857, remarried George W. Ferrell, lived to 1926",
        story="Nancy J. Throckmorton was born on June 27, 1832, at Rogersville, and died on December 2, 1926, in Richhill Township. She married Stephen Durbin Jr. and was the mother of Mary L. Durbin. After Stephen's death in 1857 she married George W. Ferrell in 1858.\n\nHer long life means Mary Durbin's mother was still living when Dora Ethel Day's children were being born in Ohio and Lebanon.",
        extra_facts=[fact("Born June 27, 1832, Rogersville; died December 2, 1926, Richhill Township; remarried George W. Ferrell in 1858.", "KD1F-4HJ")])
    add(id="p-william-day-sr", name="William Day", pid="LZ2K-TNQ", branch="paternal", confidence="probable",
        birth_date="1783", death_date="1853",
        headline="Probable father of Hiram Day",
        story="William Day lived from 1783 to 1853. FamilySearch places him as Hiram Day's father, with Mary Sutton as Hiram's mother.\n\nThe link is probable.",
        confidence_note="Probable: Generation 8 Day link.")
    add(id="p-mary-sutton", name="Mary Sutton", pid="LZ2K-TNZ", branch="paternal", confidence="probable",
        maiden="Sutton", birth_date="1786", death_date="1866",
        headline="Probable mother of Hiram Day",
        story="Mary Sutton lived from 1786 to 1866. She is placed as William Day's wife and Hiram Day's mother. The link is probable.",
        confidence_note="Probable: Generation 8 Day link.")
    add(id="p-stephen-durbin-sr", name="Stephen Durbin Sr.", pid="MWY1-821", branch="paternal",
        confidence="probable", birth_date="1780", death_date="1847",
        headline="Probable father of Stephen Durbin Jr.",
        story="Stephen Durbin Sr. lived from 1780 to 1847. He is placed as the father of Stephen Durbin Jr., with Mary Fink McDowell as the mother. The link is probable.",
        confidence_note="Probable: Generation 8 Durbin link.")
    add(id="p-mary-fink-mcdowell", name="Mary Fink McDowell", pid="KJDG-BLW", branch="paternal",
        confidence="probable", maiden="McDowell", birth_date="1790", death_date="1850",
        headline="Probable mother of Stephen Durbin Jr.",
        story="Mary Fink McDowell lived from 1790 to 1850. She is placed as Stephen Durbin Sr.'s wife. The link is probable.",
        confidence_note="Probable: Generation 8 Durbin link.")
    add(id="p-james-throckmorton", name="James Robinson Throckmorton Sr.", pid="LCXP-KFV", branch="paternal",
        confidence="probable", birth_date="1790", death_date="1885",
        headline="Probable father of Nancy J. Throckmorton",
        story="James Robinson Throckmorton Sr. lived from 1790 to 1885. He is placed as Nancy J. Throckmorton's father, with Jane Throckmorton as her mother. The link is probable.",
        confidence_note="Probable: Generation 8 Throckmorton link.")
    add(id="p-jane-throckmorton", name="Jane Throckmorton", pid="L5NP-NST", branch="paternal",
        confidence="probable", maiden="Throckmorton", birth_date="1800", death_date="1839",
        headline="Probable mother of Nancy J. Throckmorton",
        story="Jane Throckmorton lived from 1800 to 1839. She is placed as James Robinson Throckmorton Sr.'s wife and Nancy's mother. The shared surname is recorded as FamilySearch gives it; the link remains probable.",
        confidence_note="Probable: Generation 8 Throckmorton link.")

    # Bright / Lengle
    add(id="p-john-bright", name="Johannes (John) Bright (Brecht)", pid="GMST-SWM", branch="maternal",
        confidence="probable", birth_date="June 27, 1828", birth_place="Schaefferstown, Pennsylvania",
        death_date="August 23, 1912", death_place="Jackson Township, Lebanon County, Pennsylvania",
        headline="Probable father of Myerstown iron worker Morris Bright",
        story="Johannes, or John, Bright, also Brecht, was born on June 27, 1828, at Schaefferstown, and died on August 23, 1912, in Jackson Township. FamilySearch places him as Morris Bright's father, with Mary 'Polly' Wertz as Morris's mother.\n\nThe link is probable. Morris himself is verified; his parents still carry a yellow warning.",
        confidence_note="Probable: attached as Morris Bright's father.")
    add(id="p-polly-wertz", name="Mary \"Polly\" Wertz", pid="L8P5-RHH", branch="maternal",
        confidence="probable", maiden="Wertz", birth_date="August 26, 1835",
        birth_place="Jackson Township, Lebanon County, Pennsylvania", death_date="May 23, 1913",
        death_place="Myerstown, Pennsylvania",
        headline="Probable mother of Morris Bright",
        story="Mary 'Polly' Wertz was born on August 26, 1835, in Jackson Township, and died on May 23, 1913, in Myerstown. She is placed as John Bright's wife and Morris Bright's mother. The link is probable.",
        confidence_note="Probable: attached as Morris Bright's mother.")
    add(id="p-jared-lengel", name="Jared James Lengel", pid="LHG6-GD7", branch="maternal",
        confidence="probable", birth_date="January 26, 1828", birth_place="Rehrersburg, Pennsylvania",
        death_date="December 18, 1880", death_place="Bethel Township, Pennsylvania",
        headline="Probable father of Jennie M. Lengle",
        story="Jared James Lengel was born on January 26, 1828, at Rehrersburg, and died on December 18, 1880, in Bethel Township. He is placed as the father of Jennie M. Lengle, Morris Bright's wife. The link is probable.",
        confidence_note="Probable: attached as Jennie M. Lengle's father.")
    add(id="p-catharine-swope", name="Catharine Swope (Schwob)", pid="L489-SQL", branch="maternal",
        confidence="probable", maiden="Swope", birth_date="July 3, 1831",
        birth_place="North Lebanon Township, Pennsylvania", death_date="November 24, 1907",
        headline="Probable mother of Jennie M. Lengle",
        story="Catharine Swope, also Schwob, was born on July 3, 1831, in North Lebanon Township, and died on November 24, 1907. She is placed as Jared Lengel's wife and Jennie's mother. The link is probable.",
        confidence_note="Probable: attached as Jennie M. Lengle's mother.")
    add(id="p-jonas-bright", name="Jonas Bright", pid="K4LW-4HD", branch="maternal", confidence="probable",
        birth_date="1802", death_date="1878",
        headline="Probable Bright grandfather of Morris Bright",
        story="Jonas Bright lived from 1802 to 1878. He is placed as John Bright's father, with Rebecca Leidig as the mother. The link is probable.",
        confidence_note="Probable: Generation 8 Bright link.")
    add(id="p-rebecca-leidig", name="Rebecca Leidig", pid="LH69-P5H", branch="maternal", confidence="probable",
        maiden="Leidig", birth_date="1803", death_date="1876",
        headline="Probable mother of John Bright",
        story="Rebecca Leidig lived from 1803 to 1876. She is placed as Jonas Bright's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Bright link.")
    add(id="p-william-wertz", name="William Wertz", pid="GBNH-ZST", branch="maternal", confidence="probable",
        birth_date="1813", death_date="1848",
        headline="Probable father of Mary 'Polly' Wertz",
        story="William Wertz lived from 1813 to 1848. He is placed as Polly Wertz's father, with Elinor Knoll as her mother. The link is probable.",
        confidence_note="Probable: Generation 8 Wertz link.")
    add(id="p-elinor-knoll", name="Elinor Knoll", pid="P388-73N", branch="maternal", confidence="probable",
        maiden="Knoll", birth_date="1814", death_date="1893",
        headline="Probable mother of Mary 'Polly' Wertz",
        story="Elinor Knoll lived from 1814 to 1893. She is placed as William Wertz's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Wertz link.")
    add(id="p-jacob-lengel", name="Jacob Lengel", pid="LZKX-7NN", branch="maternal", confidence="probable",
        birth_date="1796", death_date="1858",
        headline="Probable father of Jared James Lengel",
        story="Jacob Lengel lived from 1796 to 1858. He is placed as Jared Lengel's father, with Elizabeth Riedy as the mother. The link is probable.",
        confidence_note="Probable: Generation 8 Lengel link.")
    add(id="p-elizabeth-riedy", name="Elizabeth Riedy", pid="LZKX-7J3", branch="maternal", confidence="probable",
        maiden="Riedy", birth_date="1795", death_date="1850",
        headline="Probable mother of Jared James Lengel",
        story="Elizabeth Riedy lived from 1795 to 1850. She is placed as Jacob Lengel's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Lengel link.")
    add(id="p-christian-schwob", name="Christian Heinrich Schwob (Swope)", pid="9XVP-8ZF", branch="maternal",
        confidence="probable", birth_date="1792", death_date="1877",
        headline="Probable father of Catharine Swope",
        story="Christian Heinrich Schwob, later Swope, lived from 1792 to 1877. He is placed as Catharine Swope's father, with Anna Marie Miller as her mother. The link is probable.",
        confidence_note="Probable: Generation 8 Swope/Schwob link.")
    add(id="p-anna-marie-miller", name="Anna Marie Miller", pid="K86X-7PW", branch="maternal",
        confidence="probable", maiden="Miller", birth_date="1795", death_date="1869",
        headline="Probable mother of Catharine Swope",
        story="Anna Marie Miller lived from 1795 to 1869. She is placed as Christian Schwob's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Swope link.")

    # Seyfert / Arnold
    add(id="p-elizabeth-arnold-seyfert", name="Elizabeth Arnold", pid="9J99-HMR", branch="paternal",
        confidence="verified", maiden="Arnold", birth_date="May 12, 1834",
        birth_place="North Lebanon Township, Lebanon County, Pennsylvania",
        death_date="September 20, 1914", death_place="Lebanon, Pennsylvania",
        headline="Ambrose Seyfert's mother, sister of Sarah Ann Arnold, buried at St. Mary's",
        story="Elizabeth Arnold was born on May 12, 1834, in North Lebanon Township, and died on September 20, 1914. She married John Joseph Seyfert and was the mother of Ambrose Vincent Seyfert. She was buried at St. Mary Catholic Cemetery in Lebanon.\n\nHer parents were Jacob Arnold and Catharine Wolf — the same couple who were parents of Sarah Ann Arnold, wife of Moses Arnold. That makes Elizabeth and Sarah sisters, and it is one of the Arnold pedigree collapses on Luke's paternal side.",
        extra_facts=[fact("Born May 12, 1834, North Lebanon; died September 20, 1914; buried St. Mary Catholic, Lebanon; mother of Ambrose Vincent Seyfert; daughter of Jacob Arnold and Catharine Wolf.", "9J99-HMR")])
    add(id="p-jacob-arnold", name="Jacob Arnold", pid="K86R-K1H", branch="paternal", confidence="verified",
        birth_date="August 26, 1796", birth_place="Steitztown, Dauphin County, Pennsylvania",
        death_date="November 17, 1876",
        headline="Father of both Sarah Ann Arnold and Elizabeth Arnold Seyfert",
        story="Jacob Arnold was born on August 26, 1796, at Steitztown in Dauphin County, and died on November 17, 1876. He married Catharine Wolf on October 13, 1816, in Lebanon. They were the parents of Sarah Ann Arnold, who married Moses Arnold, and of Elizabeth Arnold, who married John Joseph Seyfert.\n\nBecause Sarah and Elizabeth sit on two different descendant paths to Luke, Jacob appears twice on the fan chart. He is one person with one identifier.",
        extra_facts=[fact("Born August 26, 1796, Steitztown; died November 17, 1876; married Catharine Wolf October 13, 1816, Lebanon; father of Sarah Ann Arnold and Elizabeth Arnold.", "K86R-K1H")])
    add(id="p-catharine-wolf", name="Catharine Wolf", pid="LYRQ-L4X", branch="paternal", confidence="verified",
        maiden="Wolf", birth_date="December 16, 1794", birth_place="Lebanon, Pennsylvania",
        death_date="November 23, 1870",
        headline="Lebanon Wolf mother of Sarah Ann and Elizabeth Arnold",
        story="Catharine Wolf was born on December 16, 1794, in Lebanon, and died on November 23, 1870. She married Jacob Arnold on October 13, 1816, and was the mother of Sarah Ann Arnold and Elizabeth Arnold.\n\nA yellow warning sits on her own parents, not on her: Catharine's 1794 Lebanon birth is earlier than the reported about-1795 Cumberland County marriage of Abraham Wolf and Mary Shaner.",
        extra_facts=[fact("Born December 16, 1794, Lebanon; died November 23, 1870; married Jacob Arnold October 13, 1816.", "LYRQ-L4X")])
    add(id="p-joseph-seifert", name="Joseph Seifert", pid="LZVK-2WQ", branch="paternal", confidence="probable",
        birth_date="February 6, 1806", birth_place="Shartlesville, Bern Township, Berks County, Pennsylvania",
        death_date="March 7, 1834",
        headline="Died in 1834, the year John Joseph Seyfert was born",
        story="Joseph Seifert was born on February 6, 1806, at Shartlesville in Bern Township, Berks County, and died on March 7, 1834. He married Maria Anna Arnold. FamilySearch places him as John Joseph Seyfert's father.\n\nJohn Joseph himself is now verified as Ambrose's father. Joseph's own parent link remains probable: the 1834 death and the son's October 1834 birth fit a posthumous child, but the link is not marked verified.",
        confidence_note="Probable: attached as John Joseph Seyfert's father. The 1834 death and October 1834 birth are consistent, but the parent link is not fully verified.")
    add(id="p-maria-anna-arnold", name="Maria Anna \"Mary Ann\" Arnold", pid="2R1S-K3R", branch="paternal",
        confidence="verified", maiden="Arnold", birth_date="October 10, 1811", death_date="January 22, 1905",
        headline="Arnold widow who remarried Joseph Reinsel, with 27 sources",
        story="Maria Anna 'Mary Ann' Arnold was born on October 10, 1811, and died on January 22, 1905. FamilySearch attaches 27 sources. She married Joseph Seifert and later, in 1842, married Joseph Reinsel. She is placed as John Joseph Seyfert's mother.\n\nHer parents were Hermanus Arnold and Catharine Allwein. Catharine was a daughter of Conrad Allwein and Anna Catharina Weibel, so Mary Ann's line climbs back into the same Allwein immigrant family that already appears on both of Luke's Allwein sides.",
        extra_facts=[fact("Born October 10, 1811; died January 22, 1905; 27 sources; remarried Joseph Reinsel in 1842; daughter of Hermanus Arnold and Catharine Allwein.", "2R1S-K3R")])
    add(id="p-johannes-seyfert", name="Johannes Seyfert", pid="LC7K-KQ4", branch="paternal",
        confidence="probable", birth_date="1778", death_date="1841",
        headline="Probable father of Joseph Seifert",
        story="Johannes Seyfert lived from 1778 to 1841. He is placed as Joseph Seifert's father, with Maria Magdalena Bergner as the mother. The link is probable.",
        confidence_note="Probable: attached as Joseph Seifert's father.")
    add(id="p-maria-bergner", name="Maria Magdalena Bergner", pid="LZG7-KFB", branch="paternal",
        confidence="probable", maiden="Bergner", birth_date="1774", death_date="1853",
        headline="Probable mother of Joseph Seifert",
        story="Maria Magdalena Bergner lived from 1774 to 1853. She is placed as Johannes Seyfert's wife and Joseph Seifert's mother. The link is probable.",
        confidence_note="Probable: attached as Joseph Seifert's mother.")
    add(id="p-hermanus-arnold", name="Hermanus Arnold", pid="LH8D-2DL", branch="paternal-arnold",
        confidence="verified", birth_date="1767", death_date="1834",
        headline="Father of Harmonis Arnold and of Mary Ann Arnold, husband of Catharine Allwein",
        story="Hermanus Arnold lived from 1767 to 1834. He married Catharine Allwein about 1792. Their children included Harmonis, father of Moses Arnold, and Maria Anna, mother of John Joseph Seyfert.\n\nHermanus is therefore a shared ancestor on two paternal paths. The 1904 Annals already called Moses's grandfather pioneer Herman Arnold; Wave 3 identifies that man with the Hermanus who married Conrad Allwein's daughter.",
        extra_facts=[fact("Lived 1767–1834; married Catharine Allwein about 1792; father of Harmonis Arnold and Maria Anna Arnold.", "LH8D-2DL")])
    add(id="p-catharine-allwein-arnold", name="Catharine Allwein (Arnold)", pid="LQTS-FBS", branch="paternal-arnold",
        confidence="verified", maiden="Allwein", birth_date="March 25, 1774",
        birth_place="Berks County, Pennsylvania", death_date="February 27, 1843",
        death_place="North Lebanon Township, Lebanon County, Pennsylvania",
        headline="Conrad Allwein's daughter, reached by three paths through Luke's tree",
        story="Catharine Allwein was born on March 25, 1774, in Berks County, and died on February 27, 1843, in North Lebanon Township. She married Hermanus Arnold about 1792. She was the mother of Harmonis Arnold and of Maria Anna Arnold.\n\nShe was also the daughter of Conrad Allwein and Anna Catharina Weibel. That parentage creates a three-path pedigree collapse: Luke already reaches Conrad through Philip's two marriages, and now also through Catharine's Arnold and Seyfert descendants. She is one woman, recorded once, with every Ahnentafel number that belongs to her.",
        extra_facts=[fact("Born March 25, 1774, Berks County; died February 27, 1843, North Lebanon; married Hermanus Arnold about 1792; daughter of Conrad Allwein and Anna Catharina Weibel.", "LQTS-FBS")])
    add(id="p-jonathan-arnold", name="Jonathan Arnold", pid="LZVK-THK", branch="paternal",
        confidence="verified", birth_date="May 22, 1821", death_date="April 26, 1898",
        headline="Father of Isabella A. Arnold Seyfert",
        story="Jonathan Arnold was born on May 22, 1821, and died on April 26, 1898. He and Elizabeth Greth were the parents of Isabella A. Arnold, who married Ambrose Vincent Seyfert.\n\nIsabella's parents had been an open mystery. Wave 3 names Jonathan and Elizabeth and then continues one more generation, with those grandparents marked probable.",
        extra_facts=[fact("Born May 22, 1821; died April 26, 1898; father of Isabella A. Arnold.", "LZVK-THK")])
    add(id="p-elizabeth-greth", name="Elizabeth Greth", pid="LZVK-TZC", branch="paternal",
        confidence="verified", maiden="Greth", birth_date="January 20, 1838", death_date="May 8, 1898",
        headline="Greth mother of Isabella Arnold",
        story="Elizabeth Greth was born on January 20, 1838, and died on May 8, 1898. She married Jonathan Arnold and was the mother of Isabella A. Arnold Seyfert. Her parents are placed as Samuel Greth and Christine Arnold, both probable.",
        extra_facts=[fact("Born January 20, 1838; died May 8, 1898; mother of Isabella A. Arnold.", "LZVK-TZC")])
    add(id="p-peter-arnold", name="Peter Arnold", pid="LZP3-MN9", branch="paternal", confidence="probable",
        headline="Probable father of Jonathan Arnold",
        story="Peter Arnold is placed as Jonathan Arnold's father, with Margaret Rebecca Arentz as Jonathan's mother. Dates were not supplied in the Wave 3 brief. The link is probable.",
        confidence_note="Probable: attached as Jonathan Arnold's father; dates not confirmed in this pass.")
    add(id="p-margaret-arentz", name="Margaret Rebecca Arentz", pid="LZP3-MJ9", branch="paternal",
        confidence="probable", maiden="Arentz",
        headline="Probable Arentz mother of Jonathan Arnold",
        story="Margaret Rebecca Arentz is placed as Peter Arnold's wife and Jonathan Arnold's mother. The Arentz surname sits near the same Catholic family circle as Philip Allwein's second wife, but this record does not merge those identities. The link is probable.",
        confidence_note="Probable: attached as Jonathan Arnold's mother.")
    add(id="p-samuel-greth", name="Samuel Greth", pid="MRD7-94D", branch="paternal", confidence="probable",
        headline="Probable father of Elizabeth Greth",
        story="Samuel Greth is placed as Elizabeth Greth's father, with Christine Arnold as her mother. The link is probable.",
        confidence_note="Probable: attached as Elizabeth Greth's father.")
    add(id="p-christine-arnold", name="Christine Arnold", pid="L55Q-CXQ", branch="paternal",
        confidence="probable", maiden="Arnold",
        headline="Probable Arnold mother of Elizabeth Greth",
        story="Christine Arnold is placed as Samuel Greth's wife and Elizabeth Greth's mother. The link is probable.",
        confidence_note="Probable: attached as Elizabeth Greth's mother.")

    # Bachstädter / Hanich
    add(id="p-peter-hanisch", name="Peter Hanisch", pid="GMB8-8MS", branch="maternal", confidence="probable",
        birth_place="Yugoslavia",
        headline="Probable Hanich father of Terezija, a dead end",
        story="Peter Hanisch is placed as Terezija Hanich Bachstädter's father. FamilySearch gives Yugoslavia as the associated country, a later political label for the Croatia-Slavonia world where Terezija was born in 1876.\n\nThe link is probable and a dead end: no further parents are attached.",
        confidence_note="Probable: attached as Terezija Hanich's father. Dead end; no further parents identified.",
        mystery="Peter Hanisch's dates, village, and parents remain unidentified.")
    add(id="p-theresa-becker", name="Theresa Becker", pid="GMB8-67X", branch="maternal", confidence="probable",
        maiden="Becker", birth_place="Yugoslavia",
        headline="Probable Becker mother of Terezija Hanich",
        story="Theresa Becker is placed as Peter Hanisch's wife and Terezija Hanich's mother. The link is probable and a dead end.",
        confidence_note="Probable: attached as Terezija Hanich's mother. Dead end.",
        mystery="Theresa Becker's dates, village, and parents remain unidentified.")
    add(id="p-josephus-bachstetter", name="Josephus Bachstetter", pid="LCGG-GDX", branch="maternal",
        confidence="probable", birth_date="1788", death_date="1864",
        headline="Probable father of Joannes Bachstädter",
        story="Josephus Bachstetter lived from 1788 to 1864. He is placed as Joannes Bachstädter's father, with Anna Maria Lesch as the mother. The link is probable.",
        confidence_note="Probable: Generation 8 Bachstädter link.")
    add(id="p-anna-maria-lesch", name="Anna Maria Lesch", pid="LCGG-GDN", branch="maternal",
        confidence="probable", maiden="Lesch", birth_date="1788", death_date="1870",
        headline="Probable mother of Joannes Bachstädter",
        story="Anna Maria Lesch lived from 1788 to 1870. She is placed as Josephus Bachstetter's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Bachstädter link.")
    add(id="p-laurentius-bauer", name="Laurentius Bauer", pid="L44F-5XR", branch="maternal",
        confidence="probable", birth_date="1775", death_date="1858",
        headline="Probable father of Maria Bauer",
        story="Laurentius Bauer lived from 1775 to 1858. He is placed as Maria Bauer's father, with Theresia Tremmel as her mother. The link is probable.",
        confidence_note="Probable: Generation 8 Bauer link.")
    add(id="p-theresia-tremmel", name="Theresia Tremmel", pid="L44F-5XT", branch="maternal",
        confidence="probable", maiden="Tremmel", birth_date="1780", death_date="1846",
        headline="Probable mother of Maria Bauer",
        story="Theresia Tremmel lived from 1780 to 1846. She is placed as Laurentius Bauer's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Bauer link.")

    # Batch 2B Arnold / Lenich / Beamesderfer
    add(id="p-harmonis-arnold", name="Harmonis (Herman) Arnold", pid="2R1S-VRM", branch="paternal-arnold",
        confidence="verified", birth_date="December 20, 1799", birth_place="Pennsylvania",
        death_date="September 14, 1870", death_place="North Lebanon Township, Lebanon County, Pennsylvania",
        headline="Farmer and Lebanon–Philadelphia freighter, also called Harmon Smith",
        story="Harmonis, or Herman, Arnold was born on December 20, 1799, in Pennsylvania, and died on September 14, 1870, in North Lebanon Township. He was buried at St. Mary's Cemetery. FamilySearch attaches 26 sources. He farmed from 1831 to 1870 and also ran a freight route between Lebanon and Philadelphia. He is also recorded as Harmon Smith.\n\nHe married Elizabeth Schmidt on February 3, 1822, at Bernville. He was the father of Moses Arnold. His parents were Hermanus Arnold and Catharine Allwein, which ties Moses's well-documented farm biography to Conrad Allwein's daughter.",
        extra_facts=[fact("Born December 20, 1799; died September 14, 1870; buried St. Mary's; farmer 1831–1870; Lebanon–Philadelphia freight route; a.k.a. Harmon Smith; 26 sources; married Elizabeth Schmidt February 3, 1822, Bernville.", "2R1S-VRM")])
    add(id="p-elizabeth-schmidt", name="Elizabeth Schmidt", pid="KZZ8-TMQ", branch="paternal-arnold",
        confidence="verified", maiden="Schmidt", birth_date="March 26, 1804",
        birth_place="Mount Pleasant, Berks County, Pennsylvania", death_date="December 23, 1891",
        death_place="Lebanon, Pennsylvania",
        headline="Christened at Goshenhoppen, married at Bernville, mother of Moses Arnold",
        story="Elizabeth Schmidt was born on March 26, 1804, at Mount Pleasant in Berks County, and was christened at Goshenhoppen Church. She died on December 23, 1891, in Lebanon. She married Harmonis Arnold on February 3, 1822, at Bernville, and was the mother of Moses Arnold.\n\nThe 1904 Annals called her Elizabeth (Smith) Arnold of Bernville. Wave 3 restores the Schmidt form and the Goshenhoppen christening.",
        extra_facts=[fact("Born March 26, 1804, Mount Pleasant, Berks; christened Goshenhoppen; died December 23, 1891, Lebanon; married February 3, 1822, Bernville.", "KZZ8-TMQ")])
    add(id="p-philip-schmidt", name="Philip Joseph Schmidt", pid="L512-W5H", branch="paternal-arnold",
        confidence="probable", birth_date="1772", death_date="1813",
        headline="Probable father of Elizabeth Schmidt",
        story="Philip Joseph Schmidt lived from 1772 to 1813. He married Mary Magdalena on August 10, 1801, and is placed as Elizabeth Schmidt's father. The link is probable.",
        confidence_note="Probable: attached as Elizabeth Schmidt's father.")
    add(id="p-mary-magdalena-schmidt", name="Mary Magdalena", pid="MRZN-D8B", branch="paternal-arnold",
        confidence="probable",
        headline="Probable mother of Elizabeth Schmidt; maiden surname not recorded here",
        story="Mary Magdalena married Philip Joseph Schmidt on August 10, 1801. She is placed as Elizabeth Schmidt's mother. Her maiden surname is not given in the Wave 3 brief. The link is probable.",
        confidence_note="Probable: attached as Elizabeth Schmidt's mother; maiden surname not recorded.")
    add(id="p-john-arnold-1765", name="John Arnold", pid="LHFL-5G1", branch="paternal", confidence="probable",
        birth_date="1765", death_date="1822",
        headline="Probable father of Jacob Arnold",
        story="John Arnold lived from 1765 to 1822. He married Maria Eva Schmitt on May 20, 1793, in Washington Township, Schuylkill County, and is placed as Jacob Arnold's father. The link is probable.",
        confidence_note="Probable: attached as Jacob Arnold's father.")
    add(id="p-maria-eva-schmitt", name="Maria Eva Schmitt", pid="L24G-YYN", branch="paternal",
        confidence="probable", maiden="Schmitt", birth_date="1763", death_date="1823",
        headline="Married John Arnold in 1793 in Schuylkill County",
        story="Maria Eva Schmitt lived from 1763 to 1823. She married John Arnold on May 20, 1793, in Washington Township, Schuylkill County. She is placed as Jacob Arnold's mother. The link is probable.",
        confidence_note="Probable: attached as Jacob Arnold's mother.")
    add(id="p-abraham-wolf", name="Abraham Wolf", pid="G7CY-M1P", branch="paternal", confidence="probable",
        birth_date="1774", death_date="1824",
        headline="Probable father of Catharine Wolf, with a marriage-date conflict",
        story="Abraham Wolf lived from 1774 to 1824. He is placed as Catharine Wolf's father, with Mary Shaner as her mother, married about 1795 in Cumberland County.\n\nA yellow warning is required: Catharine was born in Lebanon on December 16, 1794, before that reported about-1795 Cumberland marriage. The parent couple may still be right, but the dates as attached do not sit cleanly together.",
        confidence_note="Probable and conflicted: Catharine Wolf was born December 16, 1794, in Lebanon, while Abraham Wolf and Mary Shaner are reported married about 1795 in Cumberland County.")
    add(id="p-mary-shaner", name="Mary Shaner", pid="L25J-CMQ", branch="paternal", confidence="probable",
        maiden="Shaner", birth_date="1777",
        headline="Probable mother of Catharine Wolf, flagged for the 1794/1795 conflict",
        story="Mary Shaner was born in 1777. She is placed as Abraham Wolf's wife and Catharine Wolf's mother. The same date conflict applies: Catharine's 1794 Lebanon birth precedes the reported about-1795 Cumberland marriage. The link is probable.",
        confidence_note="Probable and conflicted: Catharine Wolf's 1794 Lebanon birth versus the reported about-1795 Cumberland County marriage of Abraham Wolf and Mary Shaner.")
    add(id="p-jonathan-lenich", name="Jonathan Lenich", pid="KZ3Z-BD7", branch="maternal", confidence="verified",
        birth_date="November 16, 1818", birth_place="Hamlin, Bethel Township, Pennsylvania",
        death_date="August 10, 1896", death_place="Fredericksburg, Bethel Township, Pennsylvania",
        headline="Bethel Township father of Catherine 'Kate' Lenich Allwein",
        story="Jonathan Lenich was born on November 16, 1818, at Hamlin in Bethel Township, and died on August 10, 1896, at Fredericksburg in the same township. He and Mary Elizabeth Eckenroth were the parents of Catherine A. 'Kate' Lenich, wife of Henry A. Allwein.\n\nThe verified parent link closes Kate's earlier Lenich brick wall.",
        extra_facts=[fact("Born November 16, 1818, Hamlin, Bethel Township; died August 10, 1896, Fredericksburg; father of Catherine A. Lenich.", "KZ3Z-BD7")])
    add(id="p-mary-eckenroth", name="Mary Elizabeth Eckenroth", pid="MMZ2-LZ7", branch="maternal",
        confidence="verified", maiden="Eckenroth", birth_date="June 29, 1820",
        birth_place="Lebanon, Pennsylvania", death_date="October 19, 1888",
        headline="Lebanon Eckenroth mother of Kate Lenich",
        story="Mary Elizabeth Eckenroth was born on June 29, 1820, in Lebanon, and died on October 19, 1888. She married Jonathan Lenich about 1838 in Lebanon and was the mother of Catherine A. Lenich.",
        extra_facts=[fact("Born June 29, 1820, Lebanon; died October 19, 1888; married Jonathan Lenich about 1838.", "MMZ2-LZ7")])
    add(id="p-heinrich-lenig", name="Heinrich Lenig", pid="K23Q-PQZ", branch="maternal", confidence="probable",
        birth_date="1776", death_date="1826",
        headline="Probable father of Jonathan Lenich",
        story="Heinrich Lenig lived from 1776 to 1826. He is placed as Jonathan Lenich's father, with Maria Barbara Walborn as the mother. The link is probable.",
        confidence_note="Probable: attached as Jonathan Lenich's father.")
    add(id="p-maria-walborn", name="Maria Barbara Walborn", pid="K23Q-P7Q", branch="maternal",
        confidence="probable", maiden="Walborn", birth_date="1775", death_date="1842",
        headline="Probable mother of Jonathan Lenich",
        story="Maria Barbara Walborn lived from 1775 to 1842. She is placed as Heinrich Lenig's wife. The link is probable.",
        confidence_note="Probable: attached as Jonathan Lenich's mother.")
    add(id="p-peter-eckenroth", name="Peter Eckenroth", pid="P74B-HQZ", branch="maternal",
        confidence="probable", birth_date="1785", death_date="1851",
        headline="Probable father of Mary Elizabeth Eckenroth",
        story="Peter Eckenroth lived from 1785 to 1851. He is placed as Mary Elizabeth Eckenroth's father, with Sarah Young as her mother. The link is probable.",
        confidence_note="Probable: attached as Mary Elizabeth Eckenroth's father.")
    add(id="p-sarah-young", name="Sarah Young", pid="MRRN-2FX", branch="maternal", confidence="probable",
        maiden="Young", birth_date="1793", death_date="1849",
        headline="Probable mother of Mary Elizabeth Eckenroth",
        story="Sarah Young lived from 1793 to 1849. She is placed as Peter Eckenroth's wife. The link is probable.",
        confidence_note="Probable: attached as Mary Elizabeth Eckenroth's mother.")
    add(id="p-michael-beamesderfer", name="Michael Beamesderfer (Biemensdorfer)", pid="MR5N-1GT",
        branch="maternal", confidence="verified", birth_date="February 7, 1816",
        birth_place="Lebanon, Pennsylvania", death_date="December 21, 1888",
        death_place="Schaefferstown, Pennsylvania",
        headline="Christened at Schaefferstown, father of Adam Beamesderfer",
        story="Michael Beamesderfer, also Biemensdorfer, was born on February 7, 1816, in Lebanon, christened at Schaefferstown, and died on December 21, 1888. He was buried at Schaefferstown Cemetery. He and Ellen Nora Adams were the parents of Adam Beamesderfer.\n\nFamilySearch had already named Michael and Ellen as Adam's parents, with ages at Adam's birth. Wave 3 adds Michael's own dates and burial.",
        extra_facts=[fact("Born February 7, 1816, Lebanon; christened Schaefferstown; died December 21, 1888; buried Schaefferstown Cemetery.", "MR5N-1GT")])
    add(id="p-ellen-adams", name="Ellen Nora (Elenora) Adams", pid="K298-GCF", branch="maternal",
        confidence="verified", maiden="Adams", birth_date="March 30, 1816", death_date="August 21, 1875",
        headline="Mother of twelve, including Adam Beamesderfer",
        story="Ellen Nora, or Elenora, Adams was born on March 30, 1816, and died on August 21, 1875. She married Michael Beamesderfer about 1835. They had twelve children, including Adam, born in 1855.",
        extra_facts=[fact("Born March 30, 1816; died August 21, 1875; married about 1835; 12 children.", "K298-GCF")])
    add(id="p-michael-beamesderfer-sr", name="Michael Beamesderfer Sr.", pid="G9MD-VCB", branch="maternal",
        confidence="probable", birth_date="1786", death_date="1876",
        headline="Probable father of Michael Beamesderfer",
        story="Michael Beamesderfer Sr. lived from 1786 to 1876. He is placed as the father of the younger Michael, with Eva Roth as the mother. The link is probable.",
        confidence_note="Probable: attached as Michael Beamesderfer's father.")
    add(id="p-eva-roth", name="Eva Roth (Eva Jane Rhoades)", pid="GGP5-DFZ", branch="maternal",
        confidence="probable", maiden="Roth", birth_date="1787", death_date="1858",
        headline="Probable mother of Michael Beamesderfer",
        story="Eva Roth, also recorded as Eva Jane Rhoades, lived from 1787 to 1858. She is placed as Michael Beamesderfer Sr.'s wife. The link is probable.",
        confidence_note="Probable: attached as Michael Beamesderfer's mother.")
    add(id="p-isaac-adams", name="Isaac Adams", pid="G1ZR-PQQ", branch="maternal", confidence="probable",
        headline="Probable father of Ellen Adams; no dates and no mother listed",
        story="Isaac Adams is placed as Ellen Nora Adams's father. No birth or death dates are recorded in the Wave 3 brief, and no mother is listed. This is a partial dead end, marked probable.",
        confidence_note="Probable: attached as Ellen Nora Adams's father. No dates; no mother listed; partial dead end.",
        mystery="Isaac Adams's dates, wife, and parents remain unidentified.")
    add(id="p-john-mishler", name="John D. Mishler", pid="KH34-QW5", branch="maternal", confidence="probable",
        birth_date="October 14, 1823", birth_place="Cocalico Township, Lancaster County, Pennsylvania",
        death_date="June 21, 1899", death_place="Lancaster, Pennsylvania",
        headline="Lancaster County Mishler, probable father of Elizabeth",
        story="John D. Mishler was born on October 14, 1823, in Cocalico Township, Lancaster County, and died on June 21, 1899, in Lancaster. He married Lusanna Weit on October 2, 1841, and is placed as Elizabeth Mishler's father.\n\nThe link is probable: FamilySearch attaches only two or three sources.",
        confidence_note="Probable: attached as Elizabeth Mishler's father, with only two or three sources.")
    add(id="p-lusanna-weit", name="Lusanna Weit", pid="KHRP-FN2", branch="maternal", confidence="probable",
        maiden="Weit", birth_date="March 21, 1821", death_date="April 20, 1909",
        death_place="Ephrata, Pennsylvania",
        headline="Buried at Mount Airy Union Cemetery, probable mother of Elizabeth Mishler",
        story="Lusanna Weit was born on March 21, 1821, and died on April 20, 1909. She was buried at Mount Airy Union Cemetery in Ephrata. She married John D. Mishler on October 2, 1841. The parent link to Elizabeth Mishler is probable.",
        confidence_note="Probable: attached as Elizabeth Mishler's mother, with only two or three sources.")
    add(id="p-jacob-mischler", name="Jacob Mischler", pid="L5N7-5LL", branch="maternal", confidence="probable",
        birth_date="1799", death_date="1889",
        headline="Probable father of John D. Mishler",
        story="Jacob Mischler lived from 1799 to 1889. He married Elizabeth Dornbach on April 5, 1820, and is placed as John D. Mishler's father. The link is probable.",
        confidence_note="Probable: Generation 8 Mishler link.")
    add(id="p-elizabeth-dornbach", name="Elizabeth Dornbach", pid="PQNV-XV8", branch="maternal",
        confidence="probable", maiden="Dornbach",
        headline="Married Jacob Mischler in 1820",
        story="Elizabeth Dornbach married Jacob Mischler on April 5, 1820. She is placed as John D. Mishler's mother. The link is probable.",
        confidence_note="Probable: Generation 8 Mishler link.")
    add(id="p-christoph-wheit", name="Christoph Wheit", pid="MR5V-ZMY", branch="maternal", confidence="probable",
        birth_date="1781", death_date="1859",
        headline="Probable father of Lusanna Weit",
        story="Christoph Wheit lived from 1781 to 1859. He is placed as Lusanna Weit's father, with Maria Schlebach as her mother. The link is probable.",
        confidence_note="Probable: Generation 8 Weit/Wheit link.")
    add(id="p-maria-schlebach", name="Maria Schlebach", pid="LVDK-5CN", branch="maternal", confidence="probable",
        maiden="Schlebach", birth_date="1783", death_date="1857",
        headline="Probable mother of Lusanna Weit",
        story="Maria Schlebach lived from 1783 to 1857. She is placed as Christoph Wheit's wife. The link is probable.",
        confidence_note="Probable: Generation 8 Weit link.")

    # Batch 2C
    add(id="p-heinrich-frantz-jr", name="Heinrich (Henry) Frantz Jr.", pid="L7TT-5M7", branch="paternal",
        confidence="verified", birth_date="April 17, 1753", death_date="December 5, 1836",
        death_place="Plainfield Township, Northampton County, Pennsylvania",
        headline="Revolutionary and 1812 veteran, father of Barbara Frantz",
        story="Heinrich, or Henry, Frantz Jr. was born on April 17, 1753, and died on December 5, 1836. He was buried at Plainfield Cemetery in Wind Gap, Northampton County. He served in the Revolutionary War beginning in January 1776 and later in the War of 1812. He and Maria Catharina Hahn were the parents of Barbara Frantz, Philip Allwein's first wife.\n\nBarbara's own record still carries a caution: FamilySearch shows a duplicate sibling Barbara Frantz born in 1783, and the places attached to her life wander among Berks, Northampton, and Lebanon.",
        extra_facts=[fact("Born April 17, 1753; died December 5, 1836; buried Plainfield Cemetery, Wind Gap; Revolutionary War from January 1776 and War of 1812.", "L7TT-5M7")])
    add(id="p-maria-hahn", name="Maria Catharina Hahn", pid="LH29-FQ4", branch="paternal",
        confidence="verified", maiden="Hahn", birth_date="May 18, 1756", death_date="April 18, 1842",
        death_place="Plainfield Township, Northampton County, Pennsylvania",
        headline="Hahn mother of Barbara Frantz",
        story="Maria Catharina Hahn was born on May 18, 1756, and died on April 18, 1842, in Plainfield Township. She married Heinrich Frantz Jr. and was the mother of Barbara Frantz Allwein.",
        extra_facts=[fact("Born May 18, 1756; died April 18, 1842, Plainfield Township; mother of Barbara Frantz.", "LH29-FQ4")])
    add(id="p-heinrich-frantz", name="Heinrich Frantz", pid="K2B3-518", branch="paternal", confidence="verified",
        birth_date="November 15, 1716", birth_place="Diedendorf, Alsace", death_date="March 14, 1777",
        death_place="Northampton County, Pennsylvania",
        headline="Alsatian immigrant of 1747, buried at Tohickon",
        story="Heinrich Frantz was born on November 15, 1716, at Diedendorf in Alsace, and died on March 14, 1777, in Northampton County. He was buried at Tohickon Cemetery in Bucks County. He immigrated in 1747 by way of Philadelphia and married on June 23, 1744. He was the father of Heinrich Frantz Jr.",
        extra_facts=[fact("Born November 15, 1716, Diedendorf, Alsace; died March 14, 1777; buried Tohickon Cemetery, Bucks County; immigrated 1747 via Philadelphia; married June 23, 1744.", "K2B3-518")])
    add(id="p-maria-girardin", name="Maria Susanna Girardin", pid="G3TZ-YX5", branch="paternal",
        confidence="probable", maiden="Girardin", birth_date="December 24, 1727",
        birth_place="Diedendorf, Alsace", death_date="January 1782",
        death_place="Chestnut Hill, Northampton County, Pennsylvania",
        headline="Diedendorf-born wife of Heinrich Frantz, marked probable",
        story="Maria Susanna Girardin was born on December 24, 1727, at Diedendorf, and died in January 1782 at Chestnut Hill in Northampton County. She is placed as Heinrich Frantz's wife. The person is well dated, but Wave 3 marks the link probable.",
        confidence_note="Probable: attached as Heinrich Frantz Jr.'s grandmother / Heinrich Frantz's wife.")
    add(id="p-peter-hahn", name="Peter Philip Hahn", pid="KDQ1-TZL", branch="paternal", confidence="verified",
        birth_date="December 15, 1715", birth_place="Germany", death_date="November 12, 1800",
        death_place="Plainfield Township, Northampton County, Pennsylvania",
        headline="Weaver and farmer who arrived on the Phoenix in 1744",
        story="Peter Philip Hahn was born on December 15, 1715, in Germany, and died on November 12, 1800, in Plainfield Township. He was a weaver and farmer. He arrived on October 20, 1744, on the ship Phoenix, took a 25-acre land warrant in 1753, and belonged to the German Reformed church. He was the father of Maria Catharina Hahn.",
        extra_facts=[fact("Arrived October 20, 1744, on the ship Phoenix; weaver and farmer; 25-acre land warrant 1753; German Reformed.", "KDQ1-TZL")])
    add(id="p-anna-hausmann", name="Anna Engel Hausmann", pid="L8H5-RJ1", branch="paternal",
        confidence="probable", maiden="Hausmann", birth_date="May 3, 1716", birth_place="Germany",
        death_date="August 15, 1799", death_place="Plainfield Township, Northampton County, Pennsylvania",
        headline="Probable wife of Peter Philip Hahn",
        story="Anna Engel Hausmann was born on May 3, 1716, in Germany, and died on August 15, 1799, in Plainfield Township. She is placed as Peter Philip Hahn's wife. The link is probable.",
        confidence_note="Probable: attached as Peter Philip Hahn's wife and Maria Catharina Hahn's mother.")
    add(id="p-george-adam-arentz", name="George Adam Arentz", pid="LCWJ-4LV", branch="maternal",
        confidence="probable", birth_date="September 2, 1781", birth_place="Bally, Berks County, Pennsylvania",
        death_date="August 2, 1855", death_place="Lebanon, Pennsylvania",
        headline="Bally Arentz father of Elizabeth, Philip Allwein's second wife",
        story="George Adam Arentz was born on September 2, 1781, at Bally in Berks County, and died on August 2, 1855, in Lebanon. He married Margaret Mary Eck on January 22, 1805, at Goshenhoppen. He is placed as the father of Elizabeth Eck Arentz.\n\nWave 3 lists him as verified or probable. Because that status is mixed, this chronicle keeps a yellow warning on him.",
        confidence_note="Probable: Wave 3 lists George Adam Arentz as verified/probable; the mixed status is kept visible.")
    add(id="p-margaret-eck", name="Margaret Mary Eck", pid="2HM9-PVQ", branch="maternal", confidence="verified",
        maiden="Eck", birth_date="August 8, 1783", birth_place="Longswamp, Berks County, Pennsylvania",
        death_date="June 26, 1809", death_place="Washington Township, Berks County, Pennsylvania",
        headline="Longswamp Eck mother of Elizabeth, dead in 1809",
        story="Margaret Mary Eck was born on August 8, 1783, in Longswamp, and died on June 26, 1809, in Washington Township, Berks County. She married George Adam Arentz on January 22, 1805, at Goshenhoppen. She was the mother of Elizabeth Eck Arentz, born in 1805.\n\nMargaret died when Elizabeth was about four. The earlier Mary-versus-Margaret question on Elizabeth's record is settled here in favor of Margaret.",
        extra_facts=[fact("Born August 8, 1783, Longswamp; died June 26, 1809, Washington Township; married January 22, 1805, Goshenhoppen.", "2HM9-PVQ")])
    add(id="p-jacob-arentz", name="Jacob (James) Arentz", pid="LCZP-ZMV", branch="maternal",
        confidence="probable", birth_date="November 14, 1737",
        birth_place="Assumstadt, Baden-Württemberg", death_date="January 21, 1807",
        death_place="Bally, Pennsylvania",
        headline="Verified person with two conflicting FamilySearch parent sets",
        story="Jacob, or James, Arentz was born on November 14, 1737, at Assumstadt in Baden-Württemberg, and died on January 21, 1807, at Bally. He married Margaret Schmidt on April 22, 1770, at Goshenhoppen. He was the father of George Adam Arentz.\n\nThe man himself is well identified. A yellow warning remains because FamilySearch attaches two conflicting parent sets, and those European parents are not imported here.",
        confidence_note="Yellow warning: Jacob Arentz is a verified person, but FamilySearch attaches two conflicting parent sets. Those parents are not imported.",
        mystery="Which of the two FamilySearch parent sets, if either, belongs to Jacob Arentz remains unresolved.")
    add(id="p-margaret-schmidt-arentz", name="Margaret Schmidt", pid="LCZP-67R", branch="maternal",
        confidence="verified", maiden="Schmidt", birth_date="1743", death_date="July 6, 1811",
        death_place="District Township, Berks County, Pennsylvania",
        headline="Wife of Jacob Arentz, mother of George Adam Arentz",
        story="Margaret Schmidt was born in 1743 and died on July 6, 1811, in District Township, Berks County. She married Jacob Arentz on April 22, 1770, at Goshenhoppen and was the mother of George Adam Arentz.")
    add(id="p-joseph-eck", name="Joseph Eck", pid="LR5W-9TB", branch="maternal", confidence="verified",
        birth_date="November 9, 1757", birth_place="Rockland Township, Pennsylvania",
        death_date="August 6, 1827", death_place="Berks County, Pennsylvania",
        headline="Pennsylvania militia soldier and father of Margaret Mary Eck",
        story="Joseph Eck was born on November 9, 1757, in Rockland Township, and died on August 6, 1827, in Berks County. He served in the Pennsylvania militia. He and Mary Agatha Riffel were the parents of Margaret Mary Eck. His parents were Johannes Eck and Maria Eva Catharine Stahl.",
        extra_facts=[fact("Born November 9, 1757, Rockland Township; died August 6, 1827, Berks County; Pennsylvania militia soldier.", "LR5W-9TB")])
    add(id="p-mary-riffel", name="Mary Agatha Riffel", pid="MRC1-MZT", branch="maternal", confidence="verified",
        maiden="Riffel", birth_date="August 8, 1761", birth_place="Pennsylvania",
        death_date="September 27, 1833", death_place="Longswamp, Berks County, Pennsylvania",
        headline="Longswamp mother of Margaret Mary Eck",
        story="Mary Agatha Riffel was born on August 8, 1761, in Pennsylvania, and died on September 27, 1833, in Longswamp. She married Joseph Eck and was the mother of Margaret Mary Eck.")
    add(id="p-johannes-eck", name="Johannes Eck", pid="9JHP-NT1", branch="maternal", confidence="verified",
        headline="Son of gunmaker Jacob Egg, father of Joseph Eck",
        story="Johannes Eck was the son of Jacob Egg, the 1741 Marlborough immigrant gunmaker, and the father of Joseph Eck. His wife was Maria Eva Catharine Stahl.\n\nJohannes is the hinge of an Eck pedigree collapse: his father Jacob Egg was also the father of Anna Maria Eck, who married Valentine Weibel. The same immigrant gunmaker therefore stands behind both Catharine Weibel Allwein and Elizabeth Eck Arentz.",
        extra_facts=[fact("Son of Jacob Egg; father of Joseph Eck; wife Maria Eva Catharine Stahl.", "9JHP-NT1")])
    add(id="p-maria-stahl", name="Maria Eva Catharine Stahl", pid="LLCG-TCC", branch="maternal",
        confidence="verified", maiden="Stahl",
        headline="Wife of Johannes Eck",
        story="Maria Eva Catharine Stahl was the wife of Johannes Eck and the mother of Joseph Eck. Wave 3 does not supply her dates.")
    add(id="p-valentine-weibel", name="Valentine (Johan) Weibel", pid="LH5Z-Z7J", branch="maternal",
        confidence="verified", birth_date="1720", birth_place="Gundershoffen, Alsace",
        death_date="February 28, 1777", death_place="Greenwich Township, Berks County, Pennsylvania",
        headline="Alsatian weaver and farmer, buried at Goshenhoppen",
        story="Valentine, or Johan, Weibel was born in 1720 at Gundershoffen in Alsace, and died on February 28, 1777, in Greenwich Township, Berks County. He was buried at Goshenhoppen. He was a weaver and farmer. His will is dated February 20, 1777. He and Anna Maria Eck were the parents of Anna Catharina Weibel, who married Conrad Allwein in 1773.",
        extra_facts=[fact("Born 1720, Gundershoffen, Alsace; died February 28, 1777, Greenwich Township; buried Goshenhoppen; weaver and farmer; will dated February 20, 1777.", "LH5Z-Z7J")])
    add(id="p-anna-maria-eck", name="Anna Maria Eck", pid="LH5Z-XXX", branch="maternal", confidence="verified",
        maiden="Eck", birth_date="February 4, 1727",
        birth_place="Oberbuchsiten, Solothurn, Switzerland", death_date="June 13, 1807",
        death_place="Taneytown, Maryland",
        headline="Swiss-born Eck daughter of Jacob Egg, with a 1722/1727 baptism conflict",
        story="Anna Maria Eck was born on February 4, 1727, at Oberbuchsiten in Solothurn, Switzerland, and died on June 13, 1807, at Taneytown, Maryland. She was buried at Bally. She married Valentine Weibel and was the mother of Anna Catharina Weibel.\n\nA research note remains: records disagree between a 1722 and a 1727 baptism. She was a daughter of Jacob Egg, the same gunmaker who fathered Johannes Eck.",
        notes="Baptism conflict: 1722 versus 1727. Daughter of Jacob Egg.",
        extra_facts=[fact("Born February 4, 1727, Oberbuchsiten, Switzerland; died June 13, 1807, Taneytown, Maryland; buried Bally; 1722 vs 1727 baptism conflict.", "LH5Z-XXX")])
    add(id="p-johann-jacob-wiebel", name="Johann Jacob Wiebel", pid="GCG8-4XN", branch="maternal",
        confidence="uncertain", birth_date="1685", death_date="February 1748",
        death_place="Württemberg",
        headline="Uncertain Weibel grandfather, with two conflicting parent sets",
        story="Johann Jacob Wiebel lived from 1685 to February 1748 in Württemberg. He is placed as Valentine Weibel's father. The link is uncertain: FamilySearch attaches two conflicting parent sets, and those parents are not imported.",
        confidence_note="Uncertain: two conflicting parent sets are attached on FamilySearch; European parents are not imported.",
        mystery="Which parent set, if either, belongs to Johann Jacob Wiebel remains unresolved.")
    add(id="p-anna-kheen", name="Anna Catharina Kheen", pid="LHFC-TLZ", branch="maternal",
        confidence="probable", maiden="Kheen", birth_date="1695", birth_place="Switzerland",
        headline="Probable Swiss mother of Valentine Weibel",
        story="Anna Catharina Kheen was born in 1695 in Switzerland. She is placed as Johann Jacob Wiebel's wife and Valentine Weibel's mother. The link is probable.",
        confidence_note="Probable: attached as Valentine Weibel's mother.")
    add(id="p-jacob-egg", name="Jacob Egg", pid="L4T1-VNJ", branch="maternal", confidence="verified",
        birth_date="1698", death_date="February 1748",
        death_place="Upper Salford, Montgomery County, Pennsylvania",
        headline="Gunmaker and locksmith of the 1741 Marlborough, father of two Eck lines",
        story="Jacob Egg was born in 1698 and died in February 1748 in Upper Salford, Montgomery County. He was a gunmaker and locksmith. He arrived on September 23, 1741, on the ship Marlborough, and left a will in 1748.\n\nHe was the father of Anna Maria Eck, who married Valentine Weibel, and of Johannes Eck, grandfather of Elizabeth Eck Arentz. That is a true pedigree collapse: one immigrant craftsman stands behind both of Philip Allwein's wives' maternal Eck ancestry. He appears at more than one generation on the fan chart because those two Eck paths are not the same length.",
        extra_facts=[fact("Gunmaker and locksmith; arrived September 23, 1741, on the ship Marlborough; will 1748; died February 1748, Upper Salford; father of Anna Maria Eck and Johannes Eck.", "L4T1-VNJ")])
    add(id="p-anna-kilcher", name="Anna Maria Margaret Kilcher", pid="LH2Q-2HJ", branch="maternal",
        confidence="probable", maiden="Kilcher", birth_date="about 1700", death_date="about 1740",
        headline="Probable wife of gunmaker Jacob Egg",
        story="Anna Maria Margaret Kilcher lived about 1700 to about 1740. She is placed as Jacob Egg's wife. The link is probable.",
        confidence_note="Probable: attached as Jacob Egg's wife.")

    return people


LINKS = [
    ("p-helen-onofrey", "p-john-george-onofrey", "p-mary-balshai"),
    ("p-wj-snyder", "p-michael-snyder", "p-kate-smith"),
    ("p-michael-snyder", "p-joseph-snyder", "p-elizabeth-seifert"),
    ("p-elizabeth-steckbeck", "p-moses-steckbeck", "p-harriet-glick"),
    ("p-moses-steckbeck", "p-david-steckbeck", "p-polly-arnold-steckbeck"),
    ("p-harriet-glick", "p-peter-glick", "p-elizabeth-webbert"),
    ("p-samuel-hartman", "p-ericus-hartman", "p-mary-greth"),
    ("p-clara-feyerer", "p-joseph-feyerer", "p-catharine-aurentz"),
    ("p-henrik-falk", "p-franz-falk", "p-elisabeth-maiszinger"),
    ("p-anna-czarth", "p-nick-zarth", "p-barbara-lenla"),
    ("p-franz-falk", "p-conrad-falk", "p-anna-maria-bickelhaupt"),
    ("p-elisabeth-maiszinger", "p-philipp-meisinger", "p-anna-maria-szemelroth"),
    ("p-nick-zarth", "p-jakab-czart", "p-eva-engel"),
    ("p-barbara-lenla", "p-johannes-lamle", "p-catarina-muller"),
    ("p-william-day", "p-hiram-day", "p-mary-ellen-thompson"),
    ("p-mary-durbin", "p-stephen-durbin-jr", "p-nancy-throckmorton"),
    ("p-hiram-day", "p-william-day-sr", "p-mary-sutton"),
    ("p-stephen-durbin-jr", "p-stephen-durbin-sr", "p-mary-fink-mcdowell"),
    ("p-nancy-throckmorton", "p-james-throckmorton", "p-jane-throckmorton"),
    ("p-morris-bright", "p-john-bright", "p-polly-wertz"),
    ("p-jennie-bright", "p-jared-lengel", "p-catharine-swope"),
    ("p-john-bright", "p-jonas-bright", "p-rebecca-leidig"),
    ("p-polly-wertz", "p-william-wertz", "p-elinor-knoll"),
    ("p-jared-lengel", "p-jacob-lengel", "p-elizabeth-riedy"),
    ("p-catharine-swope", "p-christian-schwob", "p-anna-marie-miller"),
    ("p-ambrose-seyfert", "p-jj-seyfert", "p-elizabeth-arnold-seyfert"),
    ("p-elizabeth-arnold-seyfert", "p-jacob-arnold", "p-catharine-wolf"),
    ("p-sarah-ann-arnold", "p-jacob-arnold", "p-catharine-wolf"),
    ("p-jj-seyfert", "p-joseph-seifert", "p-maria-anna-arnold"),
    ("p-joseph-seifert", "p-johannes-seyfert", "p-maria-bergner"),
    ("p-maria-anna-arnold", "p-hermanus-arnold", "p-catharine-allwein-arnold"),
    ("p-isabella-arnold", "p-jonathan-arnold", "p-elizabeth-greth"),
    ("p-jonathan-arnold", "p-peter-arnold", "p-margaret-arentz"),
    ("p-elizabeth-greth", "p-samuel-greth", "p-christine-arnold"),
    ("p-terezija", "p-peter-hanisch", "p-theresa-becker"),
    ("p-joannes-bach", "p-josephus-bachstetter", "p-anna-maria-lesch"),
    ("p-maria-bauer", "p-laurentius-bauer", "p-theresia-tremmel"),
    ("p-moses-arnold", "p-harmonis-arnold", "p-elizabeth-schmidt"),
    ("p-harmonis-arnold", "p-hermanus-arnold", "p-catharine-allwein-arnold"),
    ("p-elizabeth-schmidt", "p-philip-schmidt", "p-mary-magdalena-schmidt"),
    ("p-jacob-arnold", "p-john-arnold-1765", "p-maria-eva-schmitt"),
    ("p-catharine-wolf", "p-abraham-wolf", "p-mary-shaner"),
    ("p-catherine-lenich", "p-jonathan-lenich", "p-mary-eckenroth"),
    ("p-jonathan-lenich", "p-heinrich-lenig", "p-maria-walborn"),
    ("p-mary-eckenroth", "p-peter-eckenroth", "p-sarah-young"),
    ("p-adam-beam", "p-michael-beamesderfer", "p-ellen-adams"),
    ("p-michael-beamesderfer", "p-michael-beamesderfer-sr", "p-eva-roth"),
    ("p-ellen-adams", "p-isaac-adams", None),
    ("p-elizabeth-mishler", "p-john-mishler", "p-lusanna-weit"),
    ("p-john-mishler", "p-jacob-mischler", "p-elizabeth-dornbach"),
    ("p-lusanna-weit", "p-christoph-wheit", "p-maria-schlebach"),
    ("p-barbara-frantz", "p-heinrich-frantz-jr", "p-maria-hahn"),
    ("p-heinrich-frantz-jr", "p-heinrich-frantz", "p-maria-girardin"),
    ("p-maria-hahn", "p-peter-hahn", "p-anna-hausmann"),
    ("p-elizabeth-arentz", "p-george-adam-arentz", "p-margaret-eck"),
    ("p-george-adam-arentz", "p-jacob-arentz", "p-margaret-schmidt-arentz"),
    ("p-margaret-eck", "p-joseph-eck", "p-mary-riffel"),
    ("p-joseph-eck", "p-johannes-eck", "p-maria-stahl"),
    ("p-johannes-eck", "p-jacob-egg", "p-anna-kilcher"),
    ("p-catherine-weibel", "p-valentine-weibel", "p-anna-maria-eck"),
    ("p-valentine-weibel", "p-johann-jacob-wiebel", "p-anna-kheen"),
    ("p-anna-maria-eck", "p-jacob-egg", "p-anna-kilcher"),
    ("p-catharine-allwein-arnold", "p-conrad", "p-catherine-weibel"),
]


def update_existing(by_id: dict, data: dict) -> None:
    henrik = by_id["p-henrik-falk"]
    patch(
        henrik,
        birthDate="November 30, 1862",
        birthPlace="Csikóstőttős, Baranya, Hungary",
        deathDate="January 5, 1939",
        deathPlace="Milwaukee, Wisconsin",
        headline="Csikóstőttős Falk who immigrated in 1905 and died in Milwaukee in 1939",
        story="Henrik Falk was born on November 30, 1862, at Csikóstőttős in Baranya, and was baptized at Mágocs. He married Anna Maria Czarth on February 10, 1885, at Csikóstőttős. Both Henrik and Anna Maria immigrated from Hungary to the United States in 1905. The 1920 census finds them in Franklin, Milwaukee County, Wisconsin.\n\nHenrik died on January 5, 1939, in Milwaukee and was buried in Greenfield, Wisconsin. Their son János had gone earlier, in 1903, and later died in Milwaukee as well. Henrik is Luke's maternal 3× great-grandfather.",
        notes="Baptized at Mágocs. Immigrated 1905 with Anna Maria Czarth. 1920 census: Franklin, Milwaukee County, Wisconsin. Buried Greenfield, Wisconsin.",
        remainingMystery="The original Csikóstőttős and Mágocs parish images remain to be pulled into this archive.",
        newFacts=[
            fact("Born November 30, 1862, Csikóstőttős, baptized Mágocs; married Anna Maria Czarth February 10, 1885; immigrated 1905; 1920 census Franklin, Milwaukee County; died January 5, 1939, Milwaukee; buried Greenfield, Wisconsin.", "GMB6-FYW", "primary"),
        ],
    )
    add_source_if_missing(henrik, ensure_source(data, "GMB6-FYW", "Henrik Falk"))

    anna = by_id["p-anna-czarth"]
    patch(
        anna,
        birthDate="November 20, 1867",
        birthPlace="Csikóstőttős, Baranya, Hungary",
        deathDate=None,
        headline="Immigrated with Henrik in 1905; still living when he died in 1939",
        story="Anna Maria Czarth was born on November 20, 1867, at Csikóstőttős. She married Henrik Falk on February 10, 1885, in the same village. Both immigrated from Hungary to the United States in 1905, and the 1920 census finds them in Franklin, Milwaukee County, Wisconsin.\n\nShe was still alive when Henrik died in January 1939; his obituary names her. Her own death date is not in this verified record. The 1917 Lebanon marriage of their son János spells her surname Zarht.",
        notes="Immigrated 1905. 1920 census Franklin, Milwaukee County, Wisconsin. Still alive in Henrik's 1939 obituary. Death date not recorded.",
        remainingMystery="Her death date and place after 1939 remain to be found.",
        newFacts=[
            fact("Born November 20, 1867, Csikóstőttős; immigrated 1905; 1920 census Franklin, Milwaukee County; still alive in Henrik Falk's 1939 obituary.", "LHZL-R21", "primary"),
        ],
    )
    add_source_if_missing(anna, ensure_source(data, "LHZL-R21", "Anna Maria Czarth"))

    terezija = by_id["p-terezija"]
    patch(
        terezija,
        birthPlace="Đulovac, Croatia",
        deathPlace="Myerstown, Pennsylvania",
        headline="Arrived at Ellis Island on the Ivernia, November 24, 1912, with daughter Anna",
        story="Terezija Hanich was born on June 24, 1876, at Đulovac, Croatia, and died on June 26, 1962, in Myerstown, Pennsylvania. She married Joseph Bachstädter on February 17, 1896, at Đulovac.\n\nShe was not traveling with Joseph in 1912. She arrived at Ellis Island on November 24, 1912, aboard the SS Ivernia from Fiume, with daughter Anna, then 13. The manifest contact was her brother Janos Hanih; her husband was listed as Jozsef Bachstetter. Joseph had already come alone in 1906.",
        notes="Ellis Island arrival November 24, 1912, SS Ivernia from Fiume, with daughter Anna age 13. Contact: brother Janos Hanih. Husband listed as Jozsef Bachstetter.",
        remainingMystery="Her Hanich parents remain a probable dead end.",
        newFacts=[
            fact("Arrived Ellis Island November 24, 1912, aboard SS Ivernia from Fiume, with daughter Anna age 13; contact brother Janos Hanih; husband listed as Jozsef Bachstetter. Born June 24, 1876, Đulovac; died June 26, 1962, Myerstown.", "GMPS-KKQ", "primary"),
        ],
    )
    add_source_if_missing(terezija, ensure_source(data, "GMPS-KKQ", "Terezija Hanich Bachstädter"))

    anna_bach = by_id["p-anna-bach"]
    patch(
        anna_bach,
        headline="Arrived at Ellis Island at age 13 on the Ivernia with her mother, not with her father",
        story="Born August 23, 1899, in Đulovac, Anna Bachstadter arrived at Ellis Island on November 24, 1912, aboard the SS Ivernia from Fiume, traveling with her mother Terezija. Anna was 13. The manifest named her uncle Janos Hanih as contact and her father as Jozsef Bachstetter. Joseph himself had immigrated alone in 1906.\n\nAnna married János Falk in Lebanon on June 18, 1917, and was the mother of John Joseph Falk Jr. and Henry Frank Falk. After that marriage ended in divorce she remarried Jacob John Fischer on August 21, 1928, and died as Anna Fisher on March 10, 1955, in Jackson Township.",
        notes="Ellis Island arrival November 24, 1912, SS Ivernia from Fiume, age 13, with mother Terezija. Father Joseph was not on that ship.",
        remainingMystery="PA Death Certificate #24205 remains to be pulled.",
        newFacts=[
            fact("Arrived Ellis Island November 24, 1912, SS Ivernia from Fiume, age 13, with mother Terezija Hanich; father Joseph was not on the ship.", "GMPC-MNY", "primary"),
        ],
    )
    add_source_if_missing(anna_bach, ensure_source(data, "GMPC-MNY", "Anna Bachstädter"))

    joseph = by_id["p-joseph-bach"]
    patch(
        joseph,
        deathPlace="Lebanon, Pennsylvania",
        headline="Immigrated alone in 1906 on the Kronprinz Wilhelm, six years before Terezija and Anna",
        story="Joseph Bachstädter was born on July 14, 1872, at Nagyesztergár in Veszprém County, Hungary, and died on February 26, 1940, in Lebanon, Pennsylvania. He was buried at St. Gertrude's Cemetery. He married Terezija Hanich on February 17, 1896, at Đulovac.\n\nHe was not on the 1912 Ivernia. He immigrated alone six years earlier, arriving at Ellis Island on April 4, 1906, aboard the SS Kronprinz Wilhelm from Bremen, as Josef Baksteter, age 32, last residence Đurđenovac, written Dvur, Croatia. Terezija and daughter Anna followed on November 24, 1912.",
        notes="Not on the 1912 Ivernia. Arrived April 4, 1906, Ellis Island, SS Kronprinz Wilhelm from Bremen, as Josef Baksteter, age 32, last residence Đurđenovac / Dvur. Buried St. Gertrude's Cemetery.",
        remainingMystery="His 1920/1930 Lebanon census occupation and 1940 death certificate remain useful follow-up images.",
        newFacts=[
            fact("Arrived Ellis Island April 4, 1906, SS Kronprinz Wilhelm from Bremen, as Josef Baksteter, age 32, last residence Đurđenovac / Dvur, Croatia. Died February 26, 1940, Lebanon; buried St. Gertrude's Cemetery.", "GMB8-FR8", "primary"),
        ],
    )
    add_source_if_missing(joseph, ensure_source(data, "GMB8-FR8", "Joseph Bachstädter"))

    grace = by_id["p-grace-bright"]
    patch(
        grace,
        birthDate="March 25, 1895",
        birthPlace="Myerstown, Lebanon County, Pennsylvania",
        deathDate="December 3, 1981",
        deathPlace="Greenville, Mercer County, Pennsylvania",
        headline="Born in Myerstown in 1895, married Clem Allwein in 1916, died in Greenville in 1981",
        story="Grace Odelia Bright was born on March 25, 1895, in Myerstown, Lebanon County, Pennsylvania, the daughter of Morris Bright and Jennie M. Lengle. She married Clement Henry Allwein on November 25, 1916, in Lebanon. She died on December 3, 1981, in Greenville, Mercer County, Pennsylvania.\n\nEarlier Find a Grave indexing gave 1896. Wave 3 corrects the birth year to 1895.",
        notes="Birth date corrected to March 25, 1895. Married Clement Henry Allwein November 25, 1916, Lebanon.",
        remainingMystery="Her later Greenville household details remain secondary to the corrected vital dates.",
        newFacts=[
            fact("Born March 25, 1895, Myerstown; married Clement Henry Allwein November 25, 1916, Lebanon; died December 3, 1981, Greenville, Mercer County.", "KH9X-X59", "primary"),
        ],
    )
    add_source_if_missing(grace, ensure_source(data, "KH9X-X59", "Grace Odelia Bright"))

    jj = by_id["p-jj-seyfert"]
    patch(
        jj,
        confidence="verified",
        spouseIds=["p-elizabeth-arnold-seyfert"],
        headline="Verified father of Ambrose Seyfert, husband of Elizabeth Arnold",
        story="John Joseph Seyfert was born on October 10, 1834, and died on January 28, 1916. Nine sources, including censuses, now link him to his son Ambrose Vincent Seyfert. He married Elizabeth Arnold, who was Ambrose's previously missing mother.\n\nHis own parents are placed as Joseph Seifert and Maria Anna Arnold. That further link is probable: Joseph died in March 1834, and John Joseph was born that October.",
        notes="Upgraded from probable to verified. Nine sources, including censuses, link him to Ambrose Vincent Seyfert.",
        remainingMystery="Joseph Seifert as his father remains probable, not verified.",
        confidenceNote=None,
        newFacts=[
            fact("Verified as Ambrose Vincent Seyfert's father by nine sources including censuses. Married Elizabeth Arnold. Lived October 10, 1834 – January 28, 1916.", "LZGD-BDJ", "primary"),
        ],
    )
    add_source_if_missing(jj, ensure_source(data, "LZGD-BDJ", "John Joseph Seyfert"))

    ambrose = by_id["p-ambrose-seyfert"]
    patch(
        ambrose,
        remainingMystery="His occupation and the full text of death certificate #115983 remain useful, but both parents are now identified.",
        story="Born in North Lebanon Township on February 17, 1858, Ambrose Vincent Seyfert was the son of John Joseph Seyfert and Elizabeth Arnold. He spent his life in North Lebanon Township, married Isabella A. Arnold, and fathered Anna Elizabeth Seyfert and Charles Andrew Seyfert.\n\nElizabeth Arnold was a sister of Sarah Ann Arnold, Moses Arnold's wife, so Ambrose's household already sat inside the same Arnold cousin network as Luke's other paternal line. Ambrose died on Christmas Day, December 25, 1927.",
    )

    annie = by_id["p-annie-mcginley"]
    patch(
        annie,
        birthDate="March 2, 1837",
        deathDate="September 2, 1890",
        headline="Wife of Henry Marion Allwein and mother of John William; parents a FamilySearch dead end",
        story="Annie E. McGinley was born on March 2, 1837, and died on September 2, 1890. She married Henry Marion Allwein (1836–1894) and was the mother of John William Allwein (1874–1940). She was also married to John McGinley.\n\nThe spouse and son links are verified in this dataset. FamilySearch is a dead end on her parents: none are attached.",
        notes="Spouse relationship verified: married Henry Marion Allwein; mother of John William Allwein. Also married John McGinley (LVVZ-DCT). Parents are a FamilySearch dead end.",
        remainingMystery="Her parents are a dead end on FamilySearch. Whether she was born in Ireland or Pennsylvania is still unstated in this record.",
        newFacts=[
            fact("Born March 2, 1837; died September 2, 1890; married Henry Marion Allwein; mother of John William Allwein; also married John McGinley. Parents not attached on FamilySearch.", "MSJT-6GS", "secondary"),
        ],
    )
    add_source_if_missing(annie, ensure_source(data, "MSJT-6GS", "Annie E. McGinley"))
    henry_marion = by_id["p-henry-marion"]
    if "p-annie-mcginley" not in henry_marion["spouseIds"]:
        henry_marion["spouseIds"].append("p-annie-mcginley")

    polly = by_id["p-polly-mars"]
    patch(
        polly,
        birthDate="March 22, 1814",
        deathDate="March 5, 1901",
        notes="Spouse linkage verified: married William Allwein (1813–1888), son of Philip Allwein and Barbara Frantz. Parents are a dead end.",
        remainingMystery="Her parents are a dead end on the current FamilySearch record.",
        newFacts=[
            fact("Born March 22, 1814; died March 5, 1901; married William Allwein, son of Philip Allwein and Barbara Frantz. Parents not identified.", "KHF7-73G"),
        ],
    )
    add_source_if_missing(polly, ensure_source(data, "KHF7-73G", "Mary Polly Mars"))
    william = by_id["p-william"]
    if "p-polly-mars" not in william["spouseIds"]:
        william["spouseIds"].append("p-polly-mars")

    kate = by_id["p-catherine-lenich"]
    patch(
        kate,
        birthDate="July 3, 1841",
        deathDate="February 19, 1926",
        deathPlace="Lebanon, Pennsylvania",
        headline="Lived at 823 Mifflin Street; funeral at St. Mary Catholic in February 1926",
        story="Catherine A. 'Kate' Lenich was born on July 3, 1841, and died on February 19, 1926. She married Henry A. 'Harry' Allwein (1837–1919). She lived at 823 Mifflin Street in Lebanon's Ward 5. Her funeral was held on February 23, 1926, at St. Mary Catholic Church.\n\nHer parents were Jonathan Lenich and Mary Elizabeth Eckenroth of Bethel Township and Lebanon.",
        notes="Lived at 823 Mifflin St., Lebanon, Ward 5. Funeral February 23, 1926, St. Mary Catholic. Husband Henry A. Allwein.",
        remainingMystery="The original Mifflin Street census images would add household detail.",
        newFacts=[
            fact("Born July 3, 1841; died February 19, 1926; lived at 823 Mifflin St., Lebanon Ward 5; funeral February 23, 1926, St. Mary Catholic; husband Henry A. Allwein.", "LZKD-988", "primary"),
        ],
    )
    add_source_if_missing(kate, ensure_source(data, "LZKD-988", "Catherine A. Lenich"))

    hans = by_id["p-hansjacob"]
    patch(
        hans,
        notes="Arrived September 2, 1741, on the St. Andrew; passenger list qualified October 2, 1741. Shoemaker with 100 acres in Bern Township, Berks County, in 1767. Leiden parents Jacobus Joannes Allewijn and Catharina de Gunst are NOT imported: they conflict with a Palatinate/Alsace origin, including a 1717 Fürfeld baptism of Jos. Jacob Aloenz, son of Johannes and Maria Elisabetha Aloenz.",
        remainingMystery="European parents remain disputed. The Leiden Allewijn couple on FamilySearch is rejected here because it conflicts with the Fürfeld/Palatinate evidence.",
        story="Hans Jacob Allwein arrived on September 2, 1741, on the ship St. Andrew. The Philadelphia list was qualified on October 2, 1741, and names Hans Jacob Alwine, age 22. He was a shoemaker and held 100 acres in Bern Township, Berks County, in 1767. With Catharina he raised the children who became both of Luke's Allwein lines.\n\nFamilySearch attaches Leiden parents, Jacobus Joannes Allewijn and Catharina de Gunst. Those parents are not imported. They conflict with a Palatinate/Alsace origin, including a 1717 Fürfeld baptism of Jos. Jacob Aloenz, son of Johannes and Maria Elisabetha Aloenz. The dataset therefore still shows no European parents for Hans Jacob.",
        newFacts=[
            fact("Arrived September 2, 1741, on the St. Andrew; shoemaker with 100 acres in Bern Township in 1767. Leiden parents on FamilySearch are rejected as conflicting with the Fürfeld 1717 baptism evidence.", "LJL1-NZH"),
        ],
    )
    add_source_if_missing(hans, ensure_source(data, "LJL1-NZH", "Hans Jacob Allwein"))

    katrina = by_id["p-katrina"]
    patch(
        katrina,
        notes="Maiden name 'Von Hottenstein' is unsourced. No parents are attached. Occupies Ahnentafel positions on both Allwein lines.",
        remainingMystery="The Von Hottenstein surname remains unsourced, and no parents are attached.",
        story="Catharina was the wife of 1741 St. Andrew immigrant Hans Jacob Allwein. FamilySearch sometimes styles her Maria Catharina Von Hottenstein, but that surname is unsourced, and no parents are attached to her.\n\nShe remains the founding matriarch of both Allwein lines in this tree. The chronicle keeps the unsourced maiden name visible as a caution, not as a proven identity.",
    )
    add_source_if_missing(katrina, ensure_source(data, "LZGH-365", "Catharina Allwein"))

    joannes = by_id["p-joannes-bach"]
    patch(
        joannes,
        confidence="verified",
        birthDate="May 16, 1824",
        birthPlace="Nagyesztergár, Veszprém County, Hungary",
        deathDate="October 15, 1883",
        deathPlace="Đulovac, Croatia",
        headline="Nagyesztergár Bachstädter who died in Đulovac, with 34 sources",
        story="Joannes Bachstädter was born on May 16, 1824, at Nagyesztergár, and died on October 15, 1883, at Đulovac. FamilySearch attaches 34 sources. He and Maria Bauer were the parents of Joseph Bachstädter. The earlier probable status is lifted.",
        notes="Verified. 34 sources. Father of Joseph Bachstädter.",
        remainingMystery="Parish-register images would still be welcome, but the person and parent link are now verified.",
        confidenceNote=None,
        newFacts=[fact("Born May 16, 1824, Nagyesztergár; died October 15, 1883, Đulovac; 34 sources.", "GML7-Y94")],
    )
    add_source_if_missing(joannes, ensure_source(data, "GML7-Y94", "Joannes Bachstädter"))

    maria = by_id["p-maria-bauer"]
    patch(
        maria,
        confidence="verified",
        birthDate="December 29, 1829",
        birthPlace="Zirc, Hungary",
        deathDate="January 3, 1890",
        deathPlace="Đulovac, Croatia",
        headline="Zirc-born Bauer wife of Joannes, died in Đulovac, with 22 sources",
        story="Maria Bauer was born on December 29, 1829, at Zirc, and died on January 3, 1890, at Đulovac. FamilySearch attaches 22 sources. She was Joseph Bachstädter's mother. The earlier probable status is lifted.",
        notes="Verified. 22 sources. Mother of Joseph Bachstädter.",
        remainingMystery="Parish-register images would still be welcome, but the person and parent link are now verified.",
        confidenceNote=None,
        newFacts=[fact("Born December 29, 1829, Zirc; died January 3, 1890, Đulovac; 22 sources.", "GMLW-498")],
    )
    add_source_if_missing(maria, ensure_source(data, "GMLW-498", "Maria Bauer"))

    kovach = by_id["p-joseph-kovach"]
    patch(
        kovach,
        name="Joseph A. Kovach Sr.",
        birthDate="January 6, 1885",
        birthPlace="Hungary",
        deathDate="October 21, 1960",
        deathPlace="North Cornwall Township, Lebanon County, Pennsylvania",
        headline="Hungarian immigrant whose daughter Mary was born in Pocahontas, West Virginia",
        story="Joseph A. Kovach Sr. was born on January 6, 1885, in Hungary, and died on October 21, 1960, in North Cornwall Township, Lebanon County. FamilySearch records immigration in 1897 or 1907. He and Mary Gomboz were the parents of Mary M. Kovach, born in Pocahontas, West Virginia, in 1912.\n\nThe 1920 census finds the household in Fallowfield Township, Washington County, Pennsylvania. The 1930 census finds them in North Cornwall Township, Lebanon County. That path — Hungary, the West Virginia coal country, western Pennsylvania, then Lebanon — is the Kovach migration in this tree.",
        notes="Immigration 1897/1907. Daughter Mary born Pocahontas, WV. 1920 Fallowfield Twp, Washington County; 1930 North Cornwall Twp, Lebanon.",
        remainingMystery="The exact ship and the 1897 versus 1907 immigration year remain to be pinned to a manifest.",
        newFacts=[fact("Born January 6, 1885, Hungary; died October 21, 1960, North Cornwall Township; immigrated 1897/1907; 1920 Fallowfield Township; 1930 North Cornwall Township.", "LR3B-DR3")],
    )
    add_source_if_missing(kovach, ensure_source(data, "LR3B-DR3", "Joseph A. Kovach Sr."))

    gomboz = by_id["p-mary-gomboz"]
    patch(
        gomboz,
        birthDate="July 8, 1882",
        birthPlace="Hungary",
        deathDate="May 12, 1953",
        deathPlace="Lancaster, Pennsylvania",
        headline="Hungarian-born mother of Mary Kovach Arnold, later of Lancaster",
        story="Mary Gomboz was born on July 8, 1882, in Hungary, and died on May 12, 1953, in Lancaster, Pennsylvania. FamilySearch records immigration in 1908 or 1912. She was the wife of Joseph A. Kovach Sr. and the mother of Mary M. Kovach, born in Pocahontas, West Virginia.\n\nThe 1920 census places the family in Fallowfield Township, Washington County, and the 1930 census in North Cornwall Township, Lebanon County.",
        notes="Immigration 1908/1912. Died Lancaster, Pennsylvania, 1953.",
        remainingMystery="The exact ship and the 1908 versus 1912 immigration year remain to be pinned to a manifest.",
        newFacts=[fact("Born July 8, 1882, Hungary; died May 12, 1953, Lancaster; immigrated 1908/1912.", "LR3B-8PL")],
    )
    add_source_if_missing(gomboz, ensure_source(data, "LR3B-8PL", "Mary Gomboz"))

    morris = by_id["p-morris-bright"]
    patch(
        morris,
        birthDate="February 4, 1859",
        birthPlace="Myerstown, Pennsylvania",
        deathDate="April 20, 1933",
        deathPlace="Lebanon, Pennsylvania",
        headline="Myerstown iron worker, buried at Union Cemetery",
        story="Morris Bright was born on February 4, 1859, in Myerstown, and died on April 20, 1933, in Lebanon. He worked as an iron worker and was buried at Union Cemetery in Myerstown. He married Jennie M. Lengle on February 7, 1891. They were the parents of Grace Odelia Bright.",
        notes="Verified. Iron worker. Buried Union Cemetery, Myerstown. Married Jennie M. Lengle February 7, 1891.",
        remainingMystery="His parents remain probable.",
        newFacts=[fact("Born February 4, 1859, Myerstown; died April 20, 1933, Lebanon; iron worker; buried Union Cemetery, Myerstown; married Jennie M. Lengle February 7, 1891.", "LKHL-GKM")],
    )
    add_source_if_missing(morris, ensure_source(data, "LKHL-GKM", "Morris Bright"))

    jennie = by_id["p-jennie-bright"]
    patch(
        jennie,
        name="Jennie M. Lengle (Bright)",
        maidenName="Lengle",
        birthDate="January 4, 1864",
        birthPlace="Berks County, Pennsylvania",
        deathDate="October 9, 1947",
        deathPlace="Lebanon, Pennsylvania",
        headline="Berks-born Lengle wife of Morris Bright",
        story="Jennie M. Lengle, also Lengel, was born on January 4, 1864, in Berks County, and died on October 9, 1947, in Lebanon. She married Morris Bright on February 7, 1891, and was the mother of Grace Odelia Bright. Her maiden name, long missing from Grace's obituary, is now in the record.",
        notes="Verified. Maiden name Lengle/Lengel. Married Morris Bright February 7, 1891.",
        remainingMystery="Her parents remain probable.",
        newFacts=[fact("Born January 4, 1864, Berks County; died October 9, 1947, Lebanon; married Morris Bright February 7, 1891.", "LWPG-B3W")],
    )
    add_source_if_missing(jennie, ensure_source(data, "LWPG-B3W", "Jennie M. Lengle"))

    william_day = by_id["p-william-day"]
    patch(
        william_day,
        birthPlace="Richhill Township / Wind Ridge, Greene County, Pennsylvania",
        notes="Verified. Lived Richhill Township / Wind Ridge. Married Mary L. Durbin June 3, 1874.",
        remainingMystery="His parents are now identified; occupation and burial images remain useful.",
    )
    mary_durbin = by_id["p-mary-durbin"]
    patch(
        mary_durbin,
        birthDate="February 17, 1856",
        birthPlace="Waynesburg, Pennsylvania",
        notes="Verified. Born February 17, 1856, Waynesburg. Married William Albert Day June 3, 1874.",
        remainingMystery="Her parents are now identified.",
    )

    barbara = by_id["p-barbara-frantz"]
    patch(
        barbara,
        birthDate="December 22, 1783",
        notes="Duplicate sibling Barbara Frantz born 1783 appears in the FamilySearch sibling list. Places attached to her life mix Berks, Northampton, and Lebanon.",
        remainingMystery="The duplicate 1783 Barbara Frantz sibling entry and the Berks/Northampton/Lebanon place mix still need a church-book reading.",
        story="Barbara Frantz was born on December 22, 1783, and died on April 28, 1826. She married Philip Allwein on March 25, 1804. Her parents were Heinrich Frantz Jr., a Revolutionary and 1812 veteran, and Maria Catharina Hahn.\n\nA caution stays on her page: FamilySearch lists a duplicate sibling Barbara Frantz born in 1783, and the places attached to the family mix Berks, Northampton, and Lebanon. She remains Philip's first wife and the mother of the paternal Allwein branch.",
    )

    elizabeth = by_id["p-elizabeth-arentz"]
    patch(
        elizabeth,
        birthDate="March 4, 1805",
        deathDate="February 21, 1887",
        remainingMystery="The 1804 versus 1805 birth-year difference is narrowed toward March 4, 1805; the original baptism image is still the best check.",
        notes="Born March 4, 1805, Longswamp Township, Berks; christened St. Paul's Roman Catholic, Goshenhoppen; died February 21, 1887, Lebanon. Mother is Margaret Mary Eck.",
    )

    weibel = by_id["p-catherine-weibel"]
    patch(
        weibel,
        birthDate="April 25, 1753",
        birthPlace="Hereford Township, Pennsylvania",
        deathDate="September 6, 1805",
        deathPlace="Lebanon, Pennsylvania",
        remainingMystery="Her parents are now identified as Valentine Weibel and Anna Maria Eck.",
    )

    conrad = by_id["p-conrad"]
    conrad_story = conrad.get("story") or conrad.get("bio")
    extra = "\n\nConrad is now reached by three paths. Philip's two marriages already made Conrad a shared Allwein ancestor. His daughter Catharine, who married Hermanus Arnold about 1792, carries the same Conrad and Catharine Weibel couple into the Arnold and Seyfert lines. The fan chart therefore shows Conrad more than twice, always as one man."
    if "three paths" not in conrad_story:
        patch(conrad, story=conrad_story + extra, bio=(conrad.get("bio") or "") + extra)

    # Clear stale probable notes on upgraded people
    for pid in ("p-jj-seyfert", "p-joannes-bach", "p-maria-bauer"):
        if by_id[pid].get("confidence") == "verified":
            by_id[pid]["confidenceNote"] = None


def update_gaps(data: dict) -> None:
    keep = []
    resolved_starts = (
        "Should Harmon (Harmonis) Arnold",
        "Who were the parents of Elizabeth M. (Steckbeck) Arnold?",
        "Can the original 1912 Ellis Island ship manifest",
        "What are the dates and maiden name of Morris and Jennie Bright",
        "Is John Joseph Seyfert",
        "Who were the parents of Helen C. (Onofrey) Hartman",
        "Who were the parents of Samuel A. Hartman",
        "Can Joannes Bachstädter and Maria Bauer be confirmed",
        "Who were the parents of William Albert Day and Mary L. Durbin?",
        "Who were the parents of Henrik Falk and Anna Maria Czarth?",
        "Her exact Frantz parents",
    )
    for gap in data["gapsToConfirm"]:
        question = gap.get("question") or ""
        if any(question.startswith(prefix) or prefix in question for prefix in resolved_starts):
            continue
        keep.append(gap)
    keep.extend(
        [
            {
                "branch": "Both (immigrant Allwein)",
                "question": "Should the Leiden Allewijn parents attached to Hans Jacob on FamilySearch be rejected permanently?",
                "context": "Wave 3 refuses Jacobus Joannes Allewijn and Catharina de Gunst because they conflict with a Palatinate/Alsace origin and the 1717 Fürfeld baptism of Jos. Jacob Aloenz, son of Johannes and Maria Elisabetha Aloenz.",
            },
            {
                "branch": "Paternal (Glick)",
                "question": "How can Harriet Glick's May 1843 christening be reconciled with Peter Glick and Elizabeth Webbert's June 1844 marriage?",
                "context": "FamilySearch also shows duplicate sibling entries. The parent link remains probable.",
            },
            {
                "branch": "Paternal (Wolf)",
                "question": "How can Catharine Wolf's December 1794 Lebanon birth be reconciled with Abraham Wolf and Mary Shaner's reported about-1795 Cumberland marriage?",
                "context": "The parent link remains probable with a yellow warning.",
            },
            {
                "branch": "Maternal (Eck)",
                "question": "Was Anna Maria Eck baptized in 1722 or 1727?",
                "context": "Wave 3 records the conflict and keeps Jacob Egg as her father.",
            },
            {
                "branch": "Maternal (Arentz)",
                "question": "Which of the two FamilySearch parent sets belongs to Jacob (James) Arentz?",
                "context": "The man is identified; the conflicting European parents are not imported.",
            },
        ]
    )
    data["gapsToConfirm"] = keep


def update_places_and_timeline(data: dict) -> None:
    place_ids = {place["id"] for place in data["places"]}
    extras = [
        {
            "id": "pl-franklin-wi",
            "name": "Franklin, Milwaukee County",
            "region": "Wisconsin",
            "country": "United States",
            "lat": 42.8886,
            "lng": -88.0384,
            "yearStart": 1905,
            "yearEnd": 1920,
            "description": "The 1920 census finds Henrik Falk and Anna Maria Czarth in Franklin, Milwaukee County, Wisconsin, after their 1905 immigration.",
            "personIds": ["p-henrik-falk", "p-anna-czarth"],
            "eventIds": [],
        },
        {
            "id": "pl-fiume",
            "name": "Fiume",
            "region": "Adriatic port",
            "country": "Austria-Hungary",
            "lat": 45.3271,
            "lng": 14.4422,
            "yearStart": 1912,
            "yearEnd": 1912,
            "description": "Terezija Hanich and daughter Anna sailed from Fiume on the SS Ivernia and arrived at Ellis Island on November 24, 1912.",
            "personIds": ["p-terezija", "p-anna-bach"],
            "eventIds": [],
        },
    ]
    for place in extras:
        if place["id"] not in place_ids:
            data["places"].append(place)

    timeline_ids = {entry["id"] for entry in data["timeline"]}
    extras_t = [
        {
            "id": "tl-bach-1906",
            "year": 1906,
            "dateDisplay": "April 4, 1906",
            "category": "event",
            "title": "Joseph Bachstädter arrives alone on the Kronprinz Wilhelm",
            "summary": "Josef Baksteter, age 32, reached Ellis Island from Bremen, last residence Đurđenovac.",
            "narrative": "Joseph Bachstädter was not on the 1912 Ivernia. He immigrated alone on April 4, 1906, aboard the SS Kronprinz Wilhelm from Bremen.",
            "personIds": ["p-joseph-bach"],
            "placeId": "pl-ellis-island",
            "artifactIds": [],
            "sourceIds": [source_id("GMB8-FR8")],
        },
        {
            "id": "tl-ivernia-1912",
            "year": 1912,
            "dateDisplay": "November 24, 1912",
            "category": "event",
            "title": "Terezija and Anna arrive on the Ivernia",
            "summary": "Mother and daughter reached Ellis Island from Fiume; Anna was 13.",
            "narrative": "Terezija Hanich Bachstädter and Anna, age 13, arrived at Ellis Island on November 24, 1912, aboard the SS Ivernia from Fiume. The contact was Terezija's brother Janos Hanih.",
            "personIds": ["p-terezija", "p-anna-bach"],
            "placeId": "pl-ellis-island",
            "artifactIds": [],
            "sourceIds": [source_id("GMPS-KKQ"), source_id("GMPC-MNY")],
        },
        {
            "id": "tl-falk-1905",
            "year": 1905,
            "dateDisplay": "1905",
            "category": "event",
            "title": "Henrik Falk and Anna Maria Czarth immigrate to the United States",
            "summary": "The couple left Hungary in 1905 and later lived in Franklin, Milwaukee County, Wisconsin.",
            "narrative": "Henrik Falk and Anna Maria Czarth both immigrated from Hungary in 1905. The 1920 census finds them in Franklin, Milwaukee County, Wisconsin.",
            "personIds": ["p-henrik-falk", "p-anna-czarth"],
            "placeId": "pl-franklin-wi",
            "artifactIds": [],
            "sourceIds": [source_id("GMB6-FYW"), source_id("LHZL-R21")],
        },
    ]
    for entry in extras_t:
        if entry["id"] not in timeline_ids:
            data["timeline"].append(entry)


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


def main() -> None:
    data = json.loads(DATASET.read_text())
    by_id = {person["id"]: person for person in data["people"]}

    for person in new_people():
        pid = person.pop("pid")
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

    # Reciprocal spouses for updated couples
    for a, b in (
        ("p-jj-seyfert", "p-elizabeth-arnold-seyfert"),
        ("p-henry-marion", "p-annie-mcginley"),
        ("p-william", "p-polly-mars"),
        ("p-catherine-lenich", "p-henry-a"),
        ("p-conrad", "p-catherine-weibel"),
        ("p-hermanus-arnold", "p-catharine-allwein-arnold"),
    ):
        if b not in by_id[a]["spouseIds"]:
            by_id[a]["spouseIds"].append(b)
        if a not in by_id[b]["spouseIds"]:
            by_id[b]["spouseIds"].append(a)

    recompute_ahnentafel(data)
    update_gaps(data)
    update_places_and_timeline(data)

    data["generatedFrom"] = (
        "Saved research transcript of public-archive genealogy research (December 23, 2026), "
        "Wave 1 primary-source scans and citations (December 23, 2026), Wave 2 verified census, "
        "vital-record, and FamilySearch discoveries (December 23, 2026), Wave 3 FamilySearch "
        "ancestor expansion across generations 5–12 (December 23, 2026), and public-domain historical images."
    )
    data["ahnentafelNote"] = (
        "ahnenNumber is the primary Ahnentafel number. Shared ancestors occupy every position listed in ahnenNumbers. "
        "Philip Allwein, Conrad Allwein, Catharine Weibel, Hans Jacob Allwein, and Catharina remain on both Allwein lines. "
        "Wave 3 adds further collapses: Jacob Arnold and Catharine Wolf; Hermanus Arnold and Catharine Allwein; "
        "Catharine Allwein as Conrad's daughter; and Jacob Egg as father of both Anna Maria Eck and Johannes Eck."
    )

    DATASET.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    rebuild_stories(data)
    print(f"Wrote {len(data['people'])} people")


if __name__ == "__main__":
    main()
