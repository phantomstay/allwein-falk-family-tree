export type ViewId = "fan" | "tree" | "time" | "places" | "records" | "artifacts" | "timeline" | "summary";

export type TreeLayoutId = "radial" | "pedigree" | "cascade";

export type BranchId =
  | "root"
  | "paternal"
  | "paternal-arnold"
  | "maternal"
  | "maternal-hartman"
  | "both"
  | string;

export interface LifeEvent {
  date: string;
  year: number | null;
  place: string | null;
  title: string;
  description: string;
  sourceIds: string[];
}

export interface Person {
  id: string;
  name: string;
  maidenName: string | null;
  birthDate: string | null;
  birthPlace: string | null;
  deathDate: string | null;
  deathPlace: string | null;
  generation: number;
  ahnenNumber: number | null;
  ahnenNumbers: number[];
  parentIds: string[];
  spouseIds: string[];
  branch: BranchId;
  confidence: string;
  living: boolean;
  bio: string;
  headline?: string | null;
  story?: string | null;
  newFacts?: StoryFact[];
  remainingMystery?: string | null;
  lifeEvents: LifeEvent[];
  sourceIds: string[];
  artifactIds: string[];
  notes: string | null;
  confidenceNote?: string | null;
  familyAdded?: boolean;
  mustRead?: boolean;
  mustReadReason?: string | null;
}

export interface StoryFact {
  fact: string;
  source: string;
  url?: string | null;
  certainty: "primary" | "secondary" | "historical-context" | string;
}

export interface Source {
  id: string;
  title: string;
  url: string | null;
  type: string;
  citation: string;
}

export interface Artifact {
  id: string;
  title: string;
  date: string | null;
  year: number | null;
  type: string;
  location: string | null;
  archiveCitation: string | null;
  sourceUrl: string | null;
  localImagePath: string | null;
  summary: string | null;
  observations: string[];
  originalLanguage: string | null;
  originalText: string | null;
  parsedEnglishText: string | null;
  personIds: string[];
  sourceIds: string[];
  familyAdded?: boolean;
  imageDataUrl?: string | null;
  imageKind?: "archival-scan" | "artistic-reconstruction" | "historical-image" | "map" | string | null;
}

export interface TimelineEntry {
  id: string;
  year: number;
  dateDisplay: string;
  category: "story" | "event" | string;
  title: string;
  summary: string;
  narrative: string;
  personIds: string[];
  placeId: string | null;
  artifactIds: string[];
  sourceIds: string[];
}

export interface Place {
  id: string;
  name: string;
  region: string;
  country: string;
  lat: number;
  lng: number;
  yearStart: number | null;
  yearEnd: number | null;
  description: string;
  personIds: string[];
  eventIds: string[];
}

export interface ResearchGap {
  branch: string;
  question: string;
  context: string;
}

export interface Dataset {
  rootPersonId: string;
  title: string;
  generatedFrom: string;
  ahnentafelNote: string;
  people: Person[];
  sources: Source[];
  artifacts: Artifact[];
  timeline: TimelineEntry[];
  places: Place[];
  gapsToConfirm: ResearchGap[];
}

export interface PersonalNote {
  id: string;
  personId: string;
  text: string;
  createdAt: string;
}

export interface FamilyOverlay {
  people: Person[];
  artifacts: Artifact[];
  notes: PersonalNote[];
}

export type Quarter = "root" | "paternal" | "arnold" | "falk" | "hartman" | "empty";
