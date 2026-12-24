import type { Dataset, Person } from "../types";
import { isMustRead, isSharedAncestor, isUncertain } from "./family";
import { geocodePlace, isEuropean } from "./geocode";
import { birthYearOf, foldText, personHaystack } from "./years";

export interface Cohort {
  id: string;
  group: string;
  label: string;
  match: (person: Person, dataset: Dataset) => boolean;
}

function hay(person: Person): string {
  return personHaystack(person);
}

function birthHay(person: Person): string {
  return foldText(`${person.birthPlace ?? ""} ${person.deathPlace ?? ""}`);
}

function bornIn(person: Person, needles: string[]): boolean {
  const place = foldText(person.birthPlace ?? "");
  if (needles.some((needle) => place.includes(foldText(needle)))) return true;
  return false;
}

function mentions(person: Person, needles: string[]): boolean {
  const blob = hay(person);
  return needles.some((needle) => blob.includes(foldText(needle)));
}

function europeanBirth(person: Person): boolean {
  const point = geocodePlace(person.birthPlace);
  if (point && isEuropean(point)) return true;
  return /germany|switzerland|hungary|croatia|slovakia|alsace|bavaria|palatin|wurttemberg|baden|hessen|austria|france|lorraine|yugoslavia/.test(
    birthHay(person),
  );
}

export const COHORTS: Cohort[] = [
  { id: "everyone", group: "All", label: "Everyone", match: () => true },
  { id: "must-read", group: "Tree Highlights", label: "Must-read stories", match: (person) => isMustRead(person) },
  { id: "shared", group: "Tree Highlights", label: "Shared ancestors (pedigree collapse)", match: (person) => isSharedAncestor(person) },
  { id: "uncertain", group: "Tree Highlights", label: "Probable or uncertain links", match: (person) => isUncertain(person) },
  {
    id: "colonial-immigrants",
    group: "Settling Pennsylvania & America",
    label: "Colonial immigrants (1650s–1760s)",
    match: (person) => {
      const year = birthYearOf(person);
      if (year == null || year < 1650 || year > 1769) return false;
      return europeanBirth(person) || mentions(person, ["immigrant", "qualified at philadelphia", "arrived", "passenger", "st. andrew", "phoenix"]);
    },
  },
  {
    id: "st-marys",
    group: "Settling Pennsylvania & America",
    label: "St. Mary's Lebanon founders & Arnold home Masses",
    match: (person) =>
      mentions(person, ["st. mary", "st mary", "saint mary", "arnold home", "home mass", "masses in", "founders of st"]),
  },
  {
    id: "goshenhoppen",
    group: "Settling Pennsylvania & America",
    label: "Goshenhoppen Catholic mission",
    match: (person) => mentions(person, ["goshenhoppen", "bally", "most blessed sacrament", "churchville"]),
  },
  {
    id: "revolutionary",
    group: "Settling Pennsylvania & America",
    label: "Revolutionary War & early militia",
    match: (person) => mentions(person, ["revolutionary", "militia", "patriot", "continental army", "sar patriot", "dar patriot"]),
  },
  {
    id: "ellis",
    group: "Settling Pennsylvania & America",
    label: "Ellis Island & 1900s wave (1880s–1910s)",
    match: (person) => {
      if (mentions(person, ["ellis island", "ivernia"])) return true;
      const year = birthYearOf(person);
      if (year == null || year < 1860 || year > 1915) return false;
      return europeanBirth(person) || mentions(person, ["immigra", "arrived in", "steerage"]);
    },
  },
  {
    id: "palatine",
    group: "Where they came from",
    label: "Pennsylvania Dutch & Palatine German",
    match: (person) =>
      bornIn(person, ["palatin", "fürfeld", "furfeld", "alsace", "diedendorf", "gundershoffen", "württemberg", "wurttemberg", "baden", "hessen", "assumstadt", "germany"]) ||
      mentions(person, ["palatine", "pennsylvania dutch", "pennsylvania german", "pfalz"]),
  },
  {
    id: "swiss",
    group: "Where they came from",
    label: "Swiss Catholic (Solothurn & Basel)",
    match: (person) => bornIn(person, ["switzerland", "solothurn", "basel", "oberbuchsiten", "egerkingen"]) || mentions(person, ["solothurn", "oberbuchsiten", "swiss catholic", "basel"]),
  },
  {
    id: "hungarian",
    group: "Where they came from",
    label: "Hungarian & Danube Swabian",
    match: (person) =>
      bornIn(person, ["hungary", "tolna", "veszpr", "baranya", "nagyeszter", "tófű", "tofu", "csikós", "csikos", "olaszfalu", "zirc", "felsőnána", "felsonana", "kapos"]) ||
      mentions(person, ["danube swab", "hungary", "baranya", "veszprém", "veszprem"]),
  },
  {
    id: "slovak",
    group: "Where they came from",
    label: "Slovak & Upper Hungary",
    match: (person) => bornIn(person, ["slovak", "prešov", "presov", "tulčík", "tulcik"]) || mentions(person, ["slovak", "upper hungary", "tulčík", "tulcik", "prešov"]),
  },
  {
    id: "croatian",
    group: "Where they came from",
    label: "Croatian & Slavonian",
    match: (person) => bornIn(person, ["croatia", "đulovac", "dulovac", "slavonia", "fiume", "rijeka"]) || mentions(person, ["croatia", "slavon", "đulovac", "dulovac", "fiume"]),
  },
  {
    id: "bavarian",
    group: "Where they came from",
    label: "Bavarian",
    match: (person) => bornIn(person, ["bavaria", "bayern", "langenleiten"]) || mentions(person, ["bavaria", "bavarian", "langenleiten"]),
  },
  {
    id: "md-nj",
    group: "Where they came from",
    label: "Colonial Maryland & New Jersey",
    match: (person) =>
      bornIn(person, ["maryland", "new jersey", "baltimore", "freehold", "taneytown", "frederick", "monmouth", "middlesex", "morris county"]) ||
      mentions(person, ["colonial maryland", "new jersey"]),
  },
];

export function cohortById(id: string | null): Cohort {
  return COHORTS.find((cohort) => cohort.id === id) ?? COHORTS[0];
}

export function matchingPeople(dataset: Dataset, cohort: Cohort): Person[] {
  return dataset.people.filter((person) => cohort.match(person, dataset));
}

export function cohortCounts(dataset: Dataset): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const cohort of COHORTS) counts[cohort.id] = matchingPeople(dataset, cohort).length;
  return counts;
}
