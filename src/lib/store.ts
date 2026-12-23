import type { Dataset, FamilyOverlay } from "../types";

const KEY = "allwein-falk-family-overlay-v1";

export const emptyOverlay = (): FamilyOverlay => ({
  people: [],
  artifacts: [],
  notes: [],
});

export function loadOverlay(): FamilyOverlay {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return emptyOverlay();
    const parsed = JSON.parse(raw) as FamilyOverlay;
    return {
      people: Array.isArray(parsed.people) ? parsed.people : [],
      artifacts: Array.isArray(parsed.artifacts) ? parsed.artifacts : [],
      notes: Array.isArray(parsed.notes) ? parsed.notes : [],
    };
  } catch {
    return emptyOverlay();
  }
}

export function saveOverlay(overlay: FamilyOverlay): void {
  localStorage.setItem(KEY, JSON.stringify(overlay));
}

export function isDataset(value: unknown): value is Dataset {
  if (!value || typeof value !== "object") return false;
  const data = value as Dataset;
  return (
    typeof data.rootPersonId === "string" &&
    Array.isArray(data.people) &&
    Array.isArray(data.sources) &&
    Array.isArray(data.artifacts) &&
    Array.isArray(data.timeline) &&
    Array.isArray(data.places)
  );
}
