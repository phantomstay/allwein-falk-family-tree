import type { Person, Quarter } from "../types";
import { BRANCH_COLORS, BRANCH_INK, isSharedAncestor, quarterForAhnen } from "./family";
import { primaryAhnen } from "./lineage";

export const BRANCH_LABELS: Record<Exclude<Quarter, "root" | "empty">, string> = {
  paternal: "Allwein · paternal grandfather",
  arnold: "Arnold · paternal grandmother",
  falk: "Falk · maternal grandfather",
  hartman: "Hartman · maternal grandmother",
};

export function quarterForPerson(person: Person): Quarter {
  if (person.ahnenNumber === 1 || person.branch === "root") return "root";
  if (isSharedAncestor(person)) {
    const ahnen = primaryAhnen(person);
    return ahnen ? quarterForAhnen(ahnen) : "paternal";
  }
  if (person.branch === "paternal") return "paternal";
  if (person.branch === "paternal-arnold") return "arnold";
  if (person.branch === "maternal") return "falk";
  if (person.branch === "maternal-hartman") return "hartman";
  const ahnen = primaryAhnen(person);
  return ahnen ? quarterForAhnen(ahnen) : "empty";
}

export function colorForPerson(person: Person): string {
  return BRANCH_COLORS[quarterForPerson(person)];
}

export function inkForPerson(person: Person): string {
  return BRANCH_INK[quarterForPerson(person)];
}
