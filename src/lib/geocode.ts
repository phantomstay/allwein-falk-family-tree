import type { Dataset, Person } from "../types";
import { foldText } from "./years";

export interface GeoPoint {
  lat: number;
  lng: number;
  label: string;
  region: string;
  country: string;
}

interface GazetteerEntry extends GeoPoint {
  aliases: string[];
}

const GAZETTEER: GazetteerEntry[] = [
  { aliases: ["hershey, dauphin", "hershey, pennsylvania", "hershey"], lat: 40.2859, lng: -76.6502, label: "Hershey", region: "Dauphin County, Pennsylvania", country: "United States" },
  { aliases: ["2300 weavertown", "weavertown road", "lebanon ward", "lebanon, lebanon county", "lebanon, pennsylvania", "lebanon county, pennsylvania", "lebanon county"], lat: 40.3409, lng: -76.4114, label: "Lebanon", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["north lebanon township", "north lebanon"], lat: 40.3667, lng: -76.425, label: "North Lebanon Township", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["south lebanon township", "south lebanon"], lat: 40.31, lng: -76.38, label: "South Lebanon", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["north cornwall"], lat: 40.308, lng: -76.445, label: "North Cornwall Township", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["jackson township, lebanon", "jackson township"], lat: 40.341, lng: -76.287, label: "Jackson Township", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["fredericksburg, bethel", "hamlin, bethel", "bethel township, lebanon", "bethel, lebanon", "bethel township, pennsylvania", "bethel township", "bethel"], lat: 40.4762, lng: -76.288, label: "Bethel Township", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["myerstown"], lat: 40.3745, lng: -76.3027, label: "Myerstown", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["annville"], lat: 40.3295, lng: -76.5152, label: "Annville", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["mount zion"], lat: 40.3834, lng: -76.3458, label: "Mount Zion", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["schaefferstown"], lat: 40.297, lng: -76.293, label: "Schaefferstown", region: "Lebanon County, Pennsylvania", country: "United States" },
  { aliases: ["rehrersburg"], lat: 40.457, lng: -76.247, label: "Rehrersburg", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["lebanon township, dauphin", "steitztown"], lat: 40.341, lng: -76.55, label: "Lebanon Township / Steitztown", region: "Dauphin County, Pennsylvania", country: "United States" },
  { aliases: ["dauphin county", "dauphin co"], lat: 40.415, lng: -76.79, label: "Dauphin County", region: "Pennsylvania", country: "United States" },
  { aliases: ["reading, pennsylvania", "reading"], lat: 40.3356, lng: -75.9269, label: "Reading", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["goshenhoppen", "churchville", "most blessed sacrament", "bally, berks", "bally, pennsylvania", "bally"], lat: 40.4012, lng: -75.5866, label: "Goshenhoppen / Bally", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["hereford township"], lat: 40.4462, lng: -75.565, label: "Hereford Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["asperum collem", "christian henrich", "lenhartsville"], lat: 40.5731, lng: -75.8816, label: "Asperum Collem", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["windsor township, berks", "windsor township"], lat: 40.55, lng: -75.95, label: "Windsor Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["longswamp"], lat: 40.49, lng: -75.68, label: "Longswamp", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["bern township", "shartlesville"], lat: 40.415, lng: -76.05, label: "Bern Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["district township"], lat: 40.47, lng: -75.78, label: "District Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["greenwich township, berks", "greenwich township"], lat: 40.55, lng: -75.82, label: "Greenwich Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["mount pleasant, berks"], lat: 40.44, lng: -75.99, label: "Mount Pleasant", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["washington township, berks"], lat: 40.43, lng: -75.72, label: "Washington Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["rockland township"], lat: 40.47, lng: -75.7, label: "Rockland Township", region: "Berks County, Pennsylvania", country: "United States" },
  { aliases: ["berks county", "berks co"], lat: 40.4167, lng: -75.9167, label: "Berks County", region: "Pennsylvania", country: "United States" },
  { aliases: ["upper salford"], lat: 40.301, lng: -75.45, label: "Upper Salford", region: "Montgomery County, Pennsylvania", country: "United States" },
  { aliases: ["montgomery county"], lat: 40.21, lng: -75.37, label: "Montgomery County", region: "Pennsylvania", country: "United States" },
  { aliases: ["schuylkill county", "schuylkill co"], lat: 40.7, lng: -76.22, label: "Schuylkill County", region: "Pennsylvania", country: "United States" },
  { aliases: ["macungie"], lat: 40.5159, lng: -75.5552, label: "Macungie", region: "Lehigh County, Pennsylvania", country: "United States" },
  { aliases: ["lehigh township", "lehigh county", "lehigh co"], lat: 40.65, lng: -75.59, label: "Lehigh County", region: "Pennsylvania", country: "United States" },
  { aliases: ["plainfield township"], lat: 40.8231, lng: -75.2735, label: "Plainfield Township", region: "Northampton County, Pennsylvania", country: "United States" },
  { aliases: ["nazareth and bethlehem", "bethlehem", "nazareth"], lat: 40.6259, lng: -75.3705, label: "Bethlehem / Nazareth", region: "Northampton County, Pennsylvania", country: "United States" },
  { aliases: ["chestnut hill, northampton"], lat: 40.8, lng: -75.3, label: "Chestnut Hill", region: "Northampton County, Pennsylvania", country: "United States" },
  { aliases: ["northampton county"], lat: 40.75, lng: -75.31, label: "Northampton County", region: "Pennsylvania", country: "United States" },
  { aliases: ["cocalico township"], lat: 40.22, lng: -76.12, label: "Cocalico Township", region: "Lancaster County, Pennsylvania", country: "United States" },
  { aliases: ["ephrata"], lat: 40.1798, lng: -76.1788, label: "Ephrata", region: "Lancaster County, Pennsylvania", country: "United States" },
  { aliases: ["lancaster, pennsylvania", "lancaster"], lat: 40.0379, lng: -76.3055, label: "Lancaster", region: "Lancaster County, Pennsylvania", country: "United States" },
  { aliases: ["philadelphia"], lat: 39.9526, lng: -75.1652, label: "Philadelphia", region: "Pennsylvania", country: "United States" },
  { aliases: ["bucksville", "bucks county"], lat: 40.48, lng: -75.4, label: "Bucks County", region: "Pennsylvania", country: "United States" },
  { aliases: ["greenville, mercer", "greenville, pennsylvania", "greenville"], lat: 41.4045, lng: -80.3912, label: "Greenville", region: "Mercer County, Pennsylvania", country: "United States" },
  { aliases: ["richhill township", "wind ridge"], lat: 39.9121, lng: -80.4491, label: "Richhill Township", region: "Greene County, Pennsylvania", country: "United States" },
  { aliases: ["rogersville"], lat: 39.88, lng: -80.28, label: "Rogersville", region: "Greene County, Pennsylvania", country: "United States" },
  { aliases: ["waynesburg"], lat: 39.8965, lng: -80.1792, label: "Waynesburg", region: "Greene County, Pennsylvania", country: "United States" },
  { aliases: ["greene county, pennsylvania", "greene county"], lat: 39.85, lng: -80.22, label: "Greene County", region: "Pennsylvania", country: "United States" },
  { aliases: ["washington county, pennsylvania"], lat: 40.19, lng: -80.25, label: "Washington County", region: "Pennsylvania", country: "United States" },
  { aliases: ["potter township, centre", "potter township"], lat: 40.85, lng: -77.62, label: "Potter Township", region: "Centre County, Pennsylvania", country: "United States" },
  { aliases: ["jacksonville, pennsylvania", "jacksonville"], lat: 40.57, lng: -79.0, label: "Jacksonville", region: "Pennsylvania", country: "United States" },
  { aliases: ["morris township, pennsylvania"], lat: 40.9, lng: -77.3, label: "Morris Township", region: "Pennsylvania", country: "United States" },
  { aliases: ["ellis island"], lat: 40.6995, lng: -74.0396, label: "Ellis Island", region: "New York", country: "United States" },
  { aliases: ["new york"], lat: 40.7128, lng: -74.006, label: "New York", region: "New York", country: "United States" },
  { aliases: ["freehold"], lat: 40.26, lng: -74.274, label: "Freehold", region: "Monmouth County, New Jersey", country: "United States" },
  { aliases: ["middletown, monmouth"], lat: 40.394, lng: -74.117, label: "Middletown", region: "Monmouth County, New Jersey", country: "United States" },
  { aliases: ["middlesex county, new jersey", "middlesex county"], lat: 40.44, lng: -74.41, label: "Middlesex County", region: "New Jersey", country: "United States" },
  { aliases: ["morris county, new jersey", "morris county"], lat: 40.86, lng: -74.54, label: "Morris County", region: "New Jersey", country: "United States" },
  { aliases: ["new jersey"], lat: 40.0583, lng: -74.4057, label: "New Jersey", region: "New Jersey", country: "United States" },
  { aliases: ["baltimore"], lat: 39.2904, lng: -76.6122, label: "Baltimore", region: "Maryland", country: "United States" },
  { aliases: ["frederick, maryland", "frederick"], lat: 39.4143, lng: -77.4105, label: "Frederick", region: "Maryland", country: "United States" },
  { aliases: ["taneytown"], lat: 39.6579, lng: -77.1744, label: "Taneytown", region: "Maryland", country: "United States" },
  { aliases: ["maryland"], lat: 39.0458, lng: -76.6413, label: "Maryland", region: "Maryland", country: "United States" },
  { aliases: ["toronto, jefferson", "toronto"], lat: 40.4642, lng: -80.6009, label: "Toronto", region: "Jefferson County, Ohio", country: "United States" },
  { aliases: ["knox township"], lat: 40.4808, lng: -80.6375, label: "Knox Township", region: "Jefferson County, Ohio", country: "United States" },
  { aliases: ["miami county, ohio", "miami county"], lat: 40.05, lng: -84.23, label: "Miami County", region: "Ohio", country: "United States" },
  { aliases: ["pocahontas"], lat: 37.3043, lng: -81.3487, label: "Pocahontas", region: "Tazewell County, Virginia / West Virginia", country: "United States" },
  { aliases: ["boonesborough"], lat: 37.9, lng: -84.27, label: "Boonesborough", region: "Kentucky", country: "United States" },
  { aliases: ["franklin, milwaukee"], lat: 42.8886, lng: -88.0384, label: "Franklin", region: "Milwaukee County, Wisconsin", country: "United States" },
  { aliases: ["greenfield", "arlington park"], lat: 42.9709, lng: -87.9543, label: "Greenfield", region: "Milwaukee County, Wisconsin", country: "United States" },
  { aliases: ["milwaukee"], lat: 43.0389, lng: -87.9065, label: "Milwaukee", region: "Wisconsin", country: "United States" },
  { aliases: ["oberbuchsiten"], lat: 47.315, lng: 7.768, label: "Oberbuchsiten", region: "Solothurn", country: "Switzerland" },
  { aliases: ["egerkingen"], lat: 47.321, lng: 7.792, label: "Egerkingen", region: "Solothurn", country: "Switzerland" },
  { aliases: ["solothurn"], lat: 47.2088, lng: 7.5323, label: "Solothurn", region: "Solothurn", country: "Switzerland" },
  { aliases: ["basel"], lat: 47.5596, lng: 7.5886, label: "Basel", region: "Basel", country: "Switzerland" },
  { aliases: ["switzerland"], lat: 46.8182, lng: 8.2275, label: "Switzerland", region: "Switzerland", country: "Switzerland" },
  { aliases: ["langenleiten"], lat: 50.32, lng: 10.02, label: "Langenleiten", region: "Bavaria", country: "Germany" },
  { aliases: ["bavaria", "bayern"], lat: 48.7904, lng: 11.4979, label: "Bavaria", region: "Bavaria", country: "Germany" },
  { aliases: ["assumstadt", "assenheim"], lat: 49.3, lng: 9.4, label: "Assumstadt", region: "Baden-Württemberg", country: "Germany" },
  { aliases: ["baden-wurttemberg", "baden-württemberg", "wurttemberg", "württemberg"], lat: 48.6616, lng: 9.3501, label: "Baden-Württemberg", region: "Baden-Württemberg", country: "Germany" },
  { aliases: ["furfeld", "fürfeld", "northern palatinate", "palatinate", "pfalz"], lat: 49.777, lng: 7.893, label: "Palatinate", region: "Rhineland-Palatinate", country: "Germany" },
  { aliases: ["reichelsheim"], lat: 49.712, lng: 8.839, label: "Reichelsheim", region: "Odenwald, Hessen", country: "Germany" },
  { aliases: ["diedendorf"], lat: 48.87, lng: 7.22, label: "Diedendorf", region: "Alsace", country: "France" },
  { aliases: ["gundershoffen"], lat: 48.91, lng: 7.66, label: "Gundershoffen", region: "Alsace", country: "France" },
  { aliases: ["alsace", "lorraine"], lat: 48.5734, lng: 7.7521, label: "Alsace", region: "Alsace", country: "France" },
  { aliases: ["bremen"], lat: 53.0793, lng: 8.8017, label: "Bremen", region: "Bremen", country: "Germany" },
  { aliases: ["germany", "deutschland"], lat: 51.1657, lng: 10.4515, label: "Germany", region: "Germany", country: "Germany" },
  { aliases: ["rotterdam"], lat: 51.9244, lng: 4.4777, label: "Rotterdam", region: "South Holland", country: "Netherlands" },
  { aliases: ["nagyesztergar", "nagyesztergár"], lat: 47.278, lng: 17.848, label: "Nagyesztergár", region: "Veszprém County", country: "Hungary" },
  { aliases: ["veszprem", "veszprém", "zirc", "olaszfalu"], lat: 47.093, lng: 17.91, label: "Veszprém County", region: "Veszprém County", country: "Hungary" },
  { aliases: ["felsonana", "felsőnána", "tolna"], lat: 46.48, lng: 18.55, label: "Tolna", region: "Tolna County", country: "Hungary" },
  { aliases: ["csikostottos", "csikóstőttős"], lat: 46.3398, lng: 18.1547, label: "Csikóstőttős", region: "Baranya County", country: "Hungary" },
  { aliases: ["kapos-szekcso", "kapos-szekcső"], lat: 46.35, lng: 18.13, label: "Kapos-Szekcső", region: "Baranya County", country: "Hungary" },
  { aliases: ["tofu", "tófű", "egyhazaskozar", "egyházaskozár"], lat: 46.32, lng: 18.28, label: "Tófű", region: "Baranya County", country: "Hungary" },
  { aliases: ["baranya"], lat: 46.07, lng: 18.23, label: "Baranya", region: "Baranya County", country: "Hungary" },
  { aliases: ["hungary", "danube swab"], lat: 47.1625, lng: 19.5033, label: "Hungary", region: "Hungary", country: "Hungary" },
  { aliases: ["tulcik", "tulčík"], lat: 49.087, lng: 21.318, label: "Tulčík", region: "Prešov", country: "Slovakia" },
  { aliases: ["presov", "prešov", "slovakia", "upper hungary"], lat: 48.998, lng: 21.239, label: "Prešov", region: "Prešov", country: "Slovakia" },
  { aliases: ["dulovac", "đulovac"], lat: 45.6667, lng: 17.4333, label: "Đulovac", region: "Bjelovar-Bilogora", country: "Croatia" },
  { aliases: ["fiume", "rijeka"], lat: 45.3271, lng: 14.4422, label: "Fiume / Rijeka", region: "Adriatic port", country: "Croatia" },
  { aliases: ["croatia", "slavonia", "yugoslavia"], lat: 45.1, lng: 15.2, label: "Croatia", region: "Croatia-Slavonia", country: "Croatia" },
  { aliases: ["austria"], lat: 47.5162, lng: 14.5501, label: "Austria", region: "Austria", country: "Austria" },
  { aliases: ["pennsylvania"], lat: 40.5908, lng: -77.2098, label: "Pennsylvania", region: "Pennsylvania", country: "United States" },
  { aliases: ["united states"], lat: 39.8283, lng: -98.5795, label: "United States", region: "United States", country: "United States" },
];

const SORTED = [...GAZETTEER].sort((a, b) => {
  const aLen = Math.max(...a.aliases.map((alias) => alias.length));
  const bLen = Math.max(...b.aliases.map((alias) => alias.length));
  return bLen - aLen;
});

export function geocodePlace(place: string | null | undefined): GeoPoint | null {
  if (!place) return null;
  const hay = foldText(place);
  if (!hay.trim()) return null;
  for (const entry of SORTED) {
    if (entry.aliases.some((alias) => hay.includes(foldText(alias)))) {
      return { lat: entry.lat, lng: entry.lng, label: entry.label, region: entry.region, country: entry.country };
    }
  }
  return null;
}

export function geocodeFromDataset(dataset: Dataset, place: string | null | undefined): GeoPoint | null {
  const direct = geocodePlace(place);
  if (direct) return direct;
  if (!place) return null;
  const hay = foldText(place);
  const match = dataset.places.find((item) => {
    const blob = foldText(`${item.name} ${item.region} ${item.country}`);
    return hay.includes(foldText(item.name)) || blob.includes(hay);
  });
  if (!match) return null;
  return { lat: match.lat, lng: match.lng, label: match.name, region: match.region, country: match.country };
}

export interface MappedEvent {
  person: Person;
  kind: "birth" | "death" | "emigration" | "life";
  year: number | null;
  place: string;
  point: GeoPoint;
}

export function mappedEventsFor(dataset: Dataset, people: Person[]): MappedEvent[] {
  const events: MappedEvent[] = [];
  for (const person of people) {
    const birth = geocodeFromDataset(dataset, person.birthPlace);
    if (birth && person.birthPlace) {
      events.push({
        person,
        kind: "birth",
        year: person.birthDate ? Number(person.birthDate.match(/\d{4}/)?.[0] ?? "") || null : null,
        place: person.birthPlace,
        point: birth,
      });
    }
    const death = geocodeFromDataset(dataset, person.deathPlace);
    if (death && person.deathPlace) {
      events.push({
        person,
        kind: "death",
        year: person.deathDate ? Number(person.deathDate.match(/\d{4}/)?.[0] ?? "") || null : null,
        place: person.deathPlace,
        point: death,
      });
    }
    for (const event of person.lifeEvents ?? []) {
      const title = foldText(`${event.title} ${event.description ?? ""}`);
      const emigration = /ellis|immigra|arriv|ship|manifest|philadelphia|rotterdam|bremen|fiume|rijeka/.test(title);
      if (!event.place) continue;
      const point = geocodeFromDataset(dataset, event.place);
      if (!point) continue;
      if (emigration) {
        events.push({
          person,
          kind: "emigration",
          year: event.year,
          place: event.place,
          point,
        });
      }
    }
  }
  return events;
}

export function isEuropean(point: GeoPoint): boolean {
  return point.lng > -20 && point.lat > 35;
}

export function isPennsylvania(point: GeoPoint): boolean {
  return /pennsylvania/i.test(`${point.region} ${point.label} ${point.country}`) || (point.lat > 39.7 && point.lat < 42.3 && point.lng > -80.6 && point.lng < -74.6);
}

export function curvePoints(from: GeoPoint, to: GeoPoint, steps = 32): Array<[number, number]> {
  const points: Array<[number, number]> = [];
  const dx = to.lng - from.lng;
  const dy = to.lat - from.lat;
  const dist = Math.hypot(dx, dy) || 1;
  const bulge = Math.min(8, dist * 0.18);
  const mx = (from.lng + to.lng) / 2 - (dy / dist) * bulge;
  const my = (from.lat + to.lat) / 2 + (dx / dist) * bulge;
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    const lng = (1 - t) * (1 - t) * from.lng + 2 * (1 - t) * t * mx + t * t * to.lng;
    const lat = (1 - t) * (1 - t) * from.lat + 2 * (1 - t) * t * my + t * t * to.lat;
    points.push([lng, lat]);
  }
  return points;
}

export function collectPlaceStrings(dataset: Dataset): string[] {
  const places = new Set<string>();
  for (const person of dataset.people) {
    if (person.birthPlace) places.add(person.birthPlace);
    if (person.deathPlace) places.add(person.deathPlace);
    for (const event of person.lifeEvents ?? []) {
      if (event.place) places.add(event.place);
    }
  }
  for (const place of dataset.places) {
    places.add(`${place.name}, ${place.region}, ${place.country}`);
  }
  return [...places];
}
