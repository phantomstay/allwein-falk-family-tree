import type { Dataset, Person, Source } from "../types";
import { foldText } from "./years";

export type RecordCategory =
  | "Census"
  | "Church/Parish"
  | "Ship Manifest"
  | "Vital/Death Certificate"
  | "Probate/Deed"
  | "History/Secondary";

export const RECORD_CATEGORIES: RecordCategory[] = [
  "Census",
  "Church/Parish",
  "Ship Manifest",
  "Vital/Death Certificate",
  "Probate/Deed",
  "History/Secondary",
];

export function categoryForSource(source: Source): RecordCategory {
  const type = foldText(source.type);
  const title = foldText(`${source.title} ${source.citation}`);
  if (type.includes("census") || title.includes("census")) return "Census";
  if (type.includes("church") || title.includes("parish") || title.includes("baptism") || title.includes("church")) return "Church/Parish";
  if (type.includes("ship") || title.includes("passenger") || title.includes("manifest") || title.includes("st. andrew")) return "Ship Manifest";
  if (
    type.includes("death") ||
    type.includes("vital") ||
    type.includes("marriage") ||
    type.includes("obituar") ||
    type.includes("draft") ||
    type.includes("cemetery") ||
    type.includes("grave") ||
    title.includes("death certificate")
  ) {
    return "Vital/Death Certificate";
  }
  if (type.includes("deed") || type.includes("probate") || type.includes("land") || title.includes("deed") || title.includes("probate")) {
    return "Probate/Deed";
  }
  return "History/Secondary";
}

export function peopleForSource(dataset: Dataset, sourceId: string): Person[] {
  return dataset.people.filter((person) => person.sourceIds.includes(sourceId));
}

export function filterSources(
  dataset: Dataset,
  query: string,
  category: RecordCategory | "all",
  visibleIds: Set<string> | null,
): Array<{ source: Source; category: RecordCategory; people: Person[] }> {
  const q = foldText(query.trim());
  return dataset.sources
    .map((source) => {
      const people = peopleForSource(dataset, source.id).filter((person) => !visibleIds || visibleIds.has(person.id));
      return { source, category: categoryForSource(source), people };
    })
    .filter((row) => {
      if (category !== "all" && row.category !== category) return false;
      if (visibleIds && row.people.length === 0) return false;
      if (!q) return true;
      const hay = foldText(`${row.source.title} ${row.source.citation} ${row.source.type} ${row.people.map((person) => person.name).join(" ")}`);
      return hay.includes(q);
    });
}
