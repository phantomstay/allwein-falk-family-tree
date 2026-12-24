import type { Dataset, Person } from "../types";
import { childrenOf } from "./family";
import { generationOf, primaryAhnen } from "./lineage";

export interface TreeNode {
  person: Person;
  x: number;
  y: number;
  generation: number;
}

export interface TreeLink {
  from: string;
  to: string;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface TreeGraph {
  nodes: TreeNode[];
  links: TreeLink[];
  width: number;
  height: number;
}

function visiblePeople(dataset: Dataset, visibleIds: Set<string> | null): Person[] {
  const seen = new Set<string>();
  const people: Person[] = [];
  for (const person of dataset.people) {
    if (seen.has(person.id)) continue;
    if (visibleIds && !visibleIds.has(person.id)) continue;
    seen.add(person.id);
    people.push(person);
  }
  return people;
}

function linksFor(dataset: Dataset, nodes: Map<string, TreeNode>): TreeLink[] {
  const links: TreeLink[] = [];
  for (const node of nodes.values()) {
    for (const child of childrenOf(dataset, node.person.id)) {
      const childNode = nodes.get(child.id);
      if (!childNode) continue;
      links.push({
        from: node.person.id,
        to: child.id,
        x1: node.x,
        y1: node.y,
        x2: childNode.x,
        y2: childNode.y,
      });
    }
  }
  return links;
}

export function radialLayout(dataset: Dataset, visibleIds: Set<string> | null): TreeGraph {
  const people = visiblePeople(dataset, visibleIds);
  const byGen = new Map<number, Person[]>();
  let maxGen = 1;
  for (const person of people) {
    const generation = generationOf(person);
    maxGen = Math.max(maxGen, generation);
    const list = byGen.get(generation) ?? [];
    list.push(person);
    byGen.set(generation, list);
  }
  const width = 1400;
  const height = 1400;
  const cx = width / 2;
  const cy = height / 2;
  const nodes = new Map<string, TreeNode>();
  const angleFor = (person: Person, generation: number, index: number, count: number) => {
    const numbers = person.ahnenNumbers?.length ? person.ahnenNumbers : person.ahnenNumber ? [person.ahnenNumber] : [];
    if (numbers.length > 0) {
      const angles = numbers.map((ahnen) => {
        const gen = Math.floor(Math.log2(ahnen)) + 1;
        const slots = 2 ** (gen - 1);
        const slot = ahnen - slots;
        return ((slot + 0.5) / slots) * Math.PI * 2 - Math.PI / 2;
      });
      const x = angles.reduce((sum, angle) => sum + Math.cos(angle), 0);
      const y = angles.reduce((sum, angle) => sum + Math.sin(angle), 0);
      return Math.atan2(y, x);
    }
    return generation === 1 ? 0 : (index / count) * Math.PI * 2 - Math.PI / 2;
  };
  for (const [generation, list] of byGen) {
    list.sort((a, b) => (primaryAhnen(a) ?? 9999) - (primaryAhnen(b) ?? 9999) || a.name.localeCompare(b.name));
    const radius = generation === 1 ? 0 : 90 + ((generation - 2) / Math.max(1, maxGen - 2)) * 540;
    list.forEach((person, index) => {
      const angle = generation === 1 ? 0 : angleFor(person, generation, index, list.length);
      nodes.set(person.id, {
        person,
        generation,
        x: cx + radius * Math.cos(angle),
        y: cy + radius * Math.sin(angle),
      });
    });
  }
  return { nodes: [...nodes.values()], links: linksFor(dataset, nodes), width, height };
}

export function pedigreeLayout(dataset: Dataset, visibleIds: Set<string> | null, maxGeneration: number): TreeGraph {
  const people = visiblePeople(dataset, visibleIds).filter((person) => generationOf(person) <= maxGeneration);
  const byGen = new Map<number, Person[]>();
  for (const person of people) {
    const generation = generationOf(person);
    const list = byGen.get(generation) ?? [];
    list.push(person);
    byGen.set(generation, list);
  }
  const cardW = 188;
  const cardH = 78;
  const gapX = 18;
  const gapY = 86;
  let maxCount = 1;
  for (const list of byGen.values()) maxCount = Math.max(maxCount, list.length);
  const width = Math.max(980, maxCount * (cardW + gapX) + 80);
  const height = Math.max(720, maxGeneration * (cardH + gapY) + 160);
  const nodes = new Map<string, TreeNode>();
  for (const [generation, list] of byGen) {
    list.sort((a, b) => (primaryAhnen(a) ?? 9999) - (primaryAhnen(b) ?? 9999) || a.name.localeCompare(b.name));
    const rowWidth = list.length * cardW + (list.length - 1) * gapX;
    const startX = (width - rowWidth) / 2;
    const y = 48 + (generation - 1) * (cardH + gapY);
    list.forEach((person, index) => {
      nodes.set(person.id, {
        person,
        generation,
        x: startX + index * (cardW + gapX) + cardW / 2,
        y: y + cardH / 2,
      });
    });
  }
  return { nodes: [...nodes.values()], links: linksFor(dataset, nodes), width, height };
}

export function cascadeLayout(dataset: Dataset, visibleIds: Set<string> | null): TreeGraph {
  const people = visiblePeople(dataset, visibleIds);
  const byGen = new Map<number, Person[]>();
  let maxGen = 1;
  for (const person of people) {
    const generation = generationOf(person);
    maxGen = Math.max(maxGen, generation);
    const list = byGen.get(generation) ?? [];
    list.push(person);
    byGen.set(generation, list);
  }
  const width = 1800;
  const height = 1200;
  const nodes = new Map<string, TreeNode>();
  for (const [generation, list] of byGen) {
    list.sort((a, b) => (primaryAhnen(a) ?? 9999) - (primaryAhnen(b) ?? 9999) || a.name.localeCompare(b.name));
    const t = (generation - 1) / Math.max(1, maxGen - 1);
    list.forEach((person, index) => {
      const stagger = (index % 2) * 28;
      const spread = list.length === 1 ? 0 : index / (list.length - 1);
      nodes.set(person.id, {
        person,
        generation,
        x: width - 140 - t * 1480 - stagger,
        y: height - 90 - spread * (height - 180) - t * 40,
      });
    });
  }
  return { nodes: [...nodes.values()], links: linksFor(dataset, nodes), width, height };
}

export function elbowPath(link: TreeLink): string {
  const midY = (link.y1 + link.y2) / 2;
  return `M ${link.x1} ${link.y1} L ${link.x1} ${midY} L ${link.x2} ${midY} L ${link.x2} ${link.y2}`;
}
