import type { Artifact, Dataset, FamilyOverlay, Person, Quarter } from "../types";

export const BRANCH_COLORS: Record<Quarter, string> = {
  root: "#E7E1D6",
  paternal: "#D5E0CC",
  arnold: "#E7D7BE",
  falk: "#D0D8E2",
  hartman: "#E6D4D2",
  empty: "#F3F0E8",
};

export const BRANCH_INK: Record<Quarter, string> = {
  root: "#3F3C37",
  paternal: "#3E5340",
  arnold: "#6A5436",
  falk: "#3D4C5C",
  hartman: "#6A4548",
  empty: "#8A847A",
};

/** Darker Pantone-style shades of each branch hue for must-read story wedges. */
export const BRANCH_MUST_READ_COLORS: Record<Quarter, string> = {
  root: "#5C564C",
  paternal: "#456344",
  arnold: "#7A5A34",
  falk: "#355066",
  hartman: "#6E4549",
  empty: "#F3F0E8",
};

export const MUST_READ_INK = "#F6F0E4";
export const MUST_READ_INK_MUTED = "#E4D9C8";

export function quarterForAhnen(ahnen: number): Quarter {
  if (ahnen === 1) return "root";
  if (ahnen === 2) return "paternal";
  if (ahnen === 3) return "falk";
  const generation = Math.floor(Math.log2(ahnen)) + 1;
  if (generation < 3) return "root";
  const start = 2 ** (generation - 1);
  const quarterSize = 2 ** (generation - 3);
  const quarter = Math.floor((ahnen - start) / quarterSize);
  return (["paternal", "arnold", "falk", "hartman"] as const)[quarter] ?? "empty";
}

export function yearsOf(value: string | null | undefined): string {
  if (!value) return "";
  const years = value.match(/\d{4}/g);
  if (!years || years.length === 0) return value;
  if (years.length === 1) return years[0];
  if (/\bor\b|\//.test(value)) return `${years[0]}/${years[years.length - 1].slice(2)}`;
  return years[0];
}

export function lifespan(person: Person): string {
  const birth = yearsOf(person.birthDate);
  const death = yearsOf(person.deathDate);
  if (birth && death) return `${birth}–${death}`;
  if (birth && person.living) return `${birth}–`;
  if (birth) return birth;
  if (death) return `d. ${death}`;
  return "Dates unknown";
}

export function chartName(name: string): string {
  const cleaned = shortName(name)
    .replace(/\b(January|February|March|April|May|June|July|August|September|October|November|December)\b/g, "")
    .replace(/\s+/g, " ")
    .trim();
  const parts = cleaned.split(" ").filter(Boolean);
  if (parts.length <= 2) return cleaned;
  return `${parts[0]} ${parts[parts.length - 1]}`;
}

export function initials(name: string): string {
  const cleaned = name
    .replace(/"[^"]*"/g, " ")
    .replace(/\([^)]*\)/g, " ")
    .replace(/[^A-Za-zÀ-ÿ\s'-]/g, " ")
    .trim();
  const parts = cleaned.split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function relationshipLabel(ahnen: number): string {
  if (ahnen === 1) return "Self";
  const steps: Array<"father" | "mother"> = [];
  let n = ahnen;
  while (n > 1) {
    steps.push(n % 2 === 0 ? "father" : "mother");
    n = Math.floor(n / 2);
  }
  steps.reverse();
  if (steps.length === 1) return steps[0] === "father" ? "Father" : "Mother";
  const side = steps[0] === "father" ? "Paternal" : "Maternal";
  const role = steps[steps.length - 1] === "father" ? "grandfather" : "grandmother";
  const greats = steps.length - 2;
  if (greats === 0) return `${side} ${role}`;
  if (greats === 1) return `${side} great-${role}`;
  return `${side} ${greats}× great-${role}`;
}

export function relationshipsFor(person: Person): string[] {
  const numbers = person.ahnenNumbers?.length
    ? person.ahnenNumbers
    : person.ahnenNumber
      ? [person.ahnenNumber]
      : [];
  if (numbers.length === 0) return person.familyAdded ? ["Family addition"] : ["Relative"];
  return [...new Set(numbers.map((n) => relationshipLabel(n)))];
}

export function isSharedAncestor(person: Person): boolean {
  return (person.ahnenNumbers?.length ?? 0) > 1 || person.branch === "both";
}

export function sharedAncestorLabel(person: Person): string {
  if (person.branch === "both") return "Shared ancestor (both lines)";
  if ((person.ahnenNumbers?.length ?? 0) > 1) return "Shared ancestor (pedigree collapse)";
  return "Shared ancestor";
}

export function isUncertain(person: Person): boolean {
  return person.confidence !== "verified";
}

export function isMustRead(person: Person): boolean {
  return person.mustRead === true;
}

export function confidenceLabel(person: Person): string {
  if (person.confidence === "probable") return "Uncertain";
  if (person.confidence === "family-added") return "Family addition";
  return person.confidence ? person.confidence[0].toUpperCase() + person.confidence.slice(1) : "Uncertain";
}

export function confidenceReason(person: Person): string {
  const confidenceNote = person.confidenceNote?.trim();
  if (confidenceNote) return confidenceNote;
  const note = person.notes?.trim();
  if (note) return note;
  const bio = person.bio?.trim();
  if (bio) return bio;
  return `This link is marked ${person.confidence || "uncertain"} and is not fully verified in the saved record.`;
}

export function personById(dataset: Dataset, id: string): Person | undefined {
  return dataset.people.find((person) => person.id === id);
}

export function childrenOf(dataset: Dataset, personId: string): Person[] {
  const seen = new Set<string>();
  const children: Person[] = [];
  for (const person of dataset.people) {
    if (!person.parentIds.includes(personId) || seen.has(person.id) || person.id === personId) continue;
    seen.add(person.id);
    children.push(person);
  }
  return children;
}

export function artifactsForPerson(dataset: Dataset, person: Person): Artifact[] {
  const ids = new Set(person.artifactIds);
  for (const artifact of dataset.artifacts) {
    if (artifact.personIds.includes(person.id)) ids.add(artifact.id);
  }
  return dataset.artifacts.filter((artifact) => ids.has(artifact.id));
}

export function publicUrl(path: string): string {
  return `${import.meta.env.BASE_URL}${path.replace(/^\/+/, "")}`;
}

export function artifactImageSrc(artifact: Artifact): string | null {
  if (artifact.imageDataUrl) return artifact.imageDataUrl;
  if (!artifact.localImagePath) return null;
  const path = artifact.localImagePath.replace(/^\/+/, "");
  if (path.startsWith("artifacts/")) return publicUrl(path);
  const file = path.split("/").pop();
  return file ? publicUrl(`artifacts/${file}`) : null;
}

export function isArtisticReconstruction(artifact: Artifact): boolean {
  return artifact.imageKind === "artistic-reconstruction" || artifact.type === "artistic-reconstruction";
}

export function isHistoricalImage(artifact: Artifact): boolean {
  return artifact.imageKind === "historical-image";
}

export function bioParagraphs(bio: string): string[] {
  return bio
    .split(/\n\s*\n/)
    .map((part) => part.trim())
    .filter(Boolean);
}

export function safeHttpUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  try {
    const parsed = new URL(url);
    if (parsed.protocol === "http:" || parsed.protocol === "https:") return parsed.toString();
    return null;
  } catch {
    return null;
  }
}

export function shortName(name: string): string {
  return name
    .replace(/\s+/g, " ")
    .replace(/"[^"]*"/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function displayName(person: Person): string {
  return shortName(person.name);
}

export interface SearchHit {
  kind: "person" | "place" | "artifact" | "timeline" | "source";
  id: string;
  title: string;
  detail: string;
}

function foldSearch(value: string): string {
  return value
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase();
}

function matchesQuery(hay: string, query: string): boolean {
  if (hay.includes(query)) return true;
  const tokens = query.split(/\s+/).filter(Boolean);
  return tokens.length > 1 && tokens.every((token) => hay.includes(token));
}

export function searchDataset(dataset: Dataset, query: string): SearchHit[] {
  const q = foldSearch(query.trim());
  if (!q) return [];
  const hits: SearchHit[] = [];
  for (const person of dataset.people) {
    const hay = foldSearch(`${person.name} ${person.maidenName ?? ""} ${person.headline ?? ""} ${person.story ?? ""} ${person.birthPlace ?? ""} ${person.deathPlace ?? ""} ${person.bio}`);
    if (matchesQuery(hay, q)) {
      hits.push({
        kind: "person",
        id: person.id,
        title: person.name,
        detail: `${relationshipsFor(person)[0]} · ${lifespan(person)}`,
      });
    }
  }
  for (const source of dataset.sources) {
    const hay = foldSearch(`${source.title} ${source.citation} ${source.type}`);
    if (matchesQuery(hay, q)) {
      hits.push({
        kind: "source",
        id: source.id,
        title: source.title,
        detail: source.type,
      });
    }
  }
  for (const place of dataset.places) {
    const hay = foldSearch(`${place.name} ${place.region} ${place.country} ${place.description}`);
    if (matchesQuery(hay, q)) {
      hits.push({
        kind: "place",
        id: place.id,
        title: place.name,
        detail: `${place.region}, ${place.country}`,
      });
    }
  }
  for (const artifact of dataset.artifacts) {
    const hay = foldSearch(`${artifact.title} ${artifact.summary ?? ""} ${artifact.originalText ?? ""} ${artifact.location ?? ""}`);
    if (matchesQuery(hay, q)) {
      hits.push({
        kind: "artifact",
        id: artifact.id,
        title: artifact.title,
        detail: artifact.date ?? artifact.type,
      });
    }
  }
  for (const entry of dataset.timeline) {
    const hay = foldSearch(`${entry.title} ${entry.narrative} ${entry.summary} ${entry.dateDisplay}`);
    if (matchesQuery(hay, q)) {
      hits.push({
        kind: "timeline",
        id: entry.id,
        title: entry.title,
        detail: entry.dateDisplay,
      });
    }
  }
  const kindRank = (hit: SearchHit) => (hit.kind === "person" ? 0 : hit.kind === "source" ? 1 : 2);
  const rank = (hit: SearchHit) => {
    const title = foldSearch(hit.title);
    if (title === q) return 0;
    if (title.startsWith(q)) return 1;
    if (title.includes(q)) return 2;
    return 3;
  };
  return hits.sort((a, b) => kindRank(a) - kindRank(b) || rank(a) - rank(b) || a.title.localeCompare(b.title)).slice(0, 40);
}

export function mergeOverlay(base: Dataset, overlay: FamilyOverlay): Dataset {
  const people = [...base.people];
  for (const person of overlay.people) {
    const index = people.findIndex((item) => item.id === person.id);
    if (index >= 0) people[index] = person;
    else people.push(person);
  }
  const artifacts = [...base.artifacts];
  for (const artifact of overlay.artifacts) {
    const index = artifacts.findIndex((item) => item.id === artifact.id);
    if (index >= 0) artifacts[index] = artifact;
    else artifacts.push(artifact);
  }
  return { ...base, people, artifacts };
}

export function slotPersonMap(dataset: Dataset): Map<number, Person> {
  const map = new Map<number, Person>();
  const seenIds = new Set<string>();
  for (const person of dataset.people) {
    if (seenIds.has(person.id)) continue;
    seenIds.add(person.id);
    const numbers = person.ahnenNumbers?.length
      ? person.ahnenNumbers
      : person.ahnenNumber
        ? [person.ahnenNumber]
        : [];
    for (const number of numbers) {
      if (!map.has(number)) map.set(number, person);
    }
  }
  return map;
}
