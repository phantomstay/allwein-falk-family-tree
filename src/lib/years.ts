export function parseYear(value: string | null | undefined): number | null {
  if (!value) return null;
  const match = value.match(/\d{4}/);
  if (!match) return null;
  const year = Number(match[0]);
  return Number.isFinite(year) ? year : null;
}

export function birthYearOf(person: { birthDate: string | null }): number | null {
  return parseYear(person.birthDate);
}

export function deathYearOf(person: { deathDate: string | null; living?: boolean }): number | null {
  if (person.living) return null;
  return parseYear(person.deathDate);
}

export function lifespanYears(person: {
  birthDate: string | null;
  deathDate: string | null;
  living?: boolean;
}): { start: number; end: number } | null {
  const start = birthYearOf(person);
  if (start == null) return null;
  const death = deathYearOf(person);
  const end = death ?? (person.living ? new Date().getFullYear() : start + 70);
  return { start, end: Math.max(start, end) };
}

export function foldText(value: string): string {
  return value
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .toLowerCase();
}

export function personHaystack(person: {
  name: string;
  maidenName?: string | null;
  birthPlace?: string | null;
  deathPlace?: string | null;
  bio?: string | null;
  story?: string | null;
  headline?: string | null;
  notes?: string | null;
  mustReadReason?: string | null;
  remainingMystery?: string | null;
  lifeEvents?: Array<{ title?: string; place?: string | null; description?: string }>;
}): string {
  const events = (person.lifeEvents ?? [])
    .map((event) => `${event.title ?? ""} ${event.place ?? ""} ${event.description ?? ""}`)
    .join(" ");
  return foldText(
    [
      person.name,
      person.maidenName ?? "",
      person.birthPlace ?? "",
      person.deathPlace ?? "",
      person.bio ?? "",
      person.story ?? "",
      person.headline ?? "",
      person.notes ?? "",
      person.mustReadReason ?? "",
      person.remainingMystery ?? "",
      events,
    ].join(" "),
  );
}
