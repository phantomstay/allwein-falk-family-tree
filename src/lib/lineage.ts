import type { Dataset, Person } from "../types";
import { childrenOf } from "./family";

export function ancestorIds(dataset: Dataset, rootId = dataset.rootPersonId): Set<string> {
  const ids = new Set<string>();
  const stack = [rootId];
  while (stack.length > 0) {
    const id = stack.pop()!;
    if (ids.has(id)) continue;
    ids.add(id);
    const person = dataset.people.find((item) => item.id === id);
    if (!person) continue;
    for (const parentId of person.parentIds) stack.push(parentId);
  }
  return ids;
}

export function descendantIds(dataset: Dataset, personId: string): Set<string> {
  const ids = new Set<string>();
  const stack = [personId];
  while (stack.length > 0) {
    const id = stack.pop()!;
    if (ids.has(id)) continue;
    ids.add(id);
    for (const child of childrenOf(dataset, id)) stack.push(child.id);
  }
  return ids;
}

export function lineToRoot(dataset: Dataset, personIds: Iterable<string>): Set<string> {
  const ancestors = ancestorIds(dataset);
  const visible = new Set<string>([dataset.rootPersonId]);
  for (const personId of personIds) {
    if (!ancestors.has(personId) && personId !== dataset.rootPersonId) continue;
    for (const id of descendantIds(dataset, personId)) {
      if (ancestors.has(id)) visible.add(id);
    }
    visible.add(personId);
  }
  return visible;
}

export function peopleById(dataset: Dataset): Map<string, Person> {
  return new Map(dataset.people.map((person) => [person.id, person]));
}

export function generationOf(person: Person): number {
  if (person.generation) return person.generation;
  const ahnen = person.ahnenNumbers?.[0] ?? person.ahnenNumber;
  if (!ahnen) return 1;
  return Math.floor(Math.log2(ahnen)) + 1;
}

export function primaryAhnen(person: Person): number | null {
  if (person.ahnenNumbers?.length) return Math.min(...person.ahnenNumbers);
  return person.ahnenNumber;
}
