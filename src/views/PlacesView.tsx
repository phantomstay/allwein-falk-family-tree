import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import type { Dataset, Person, Place } from "../types";
import { lifespan, personById } from "../lib/family";

type YearFilter = "all" | "1700s" | "1800s" | "1900s";

interface PlacesViewProps {
  dataset: Dataset;
  focusPlaceId: string | null;
  onSelectPerson: (person: Person) => void;
  onOpenEvent: (eventId: string) => void;
}

interface Cluster {
  id: string;
  lat: number;
  lng: number;
  places: Place[];
  count: number;
  label: string;
}

function overlaps(place: Place, filter: YearFilter): boolean {
  if (filter === "all") return true;
  const start = place.yearStart ?? 0;
  const end = place.yearEnd ?? 9999;
  if (filter === "1700s") return start <= 1799 && end >= 1700;
  if (filter === "1800s") return start <= 1899 && end >= 1800;
  return start <= 2100 && end >= 1900;
}

function placeWeight(place: Place): number {
  return Math.max(1, place.personIds.length);
}

export function PlacesView({ dataset, focusPlaceId, onSelectPerson, onOpenEvent }: PlacesViewProps) {
  const mapNode = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerRef = useRef<L.LayerGroup | null>(null);
  const [filter, setFilter] = useState<YearFilter>("all");
  const [selectedId, setSelectedId] = useState<string | null>(focusPlaceId);
  const [query, setQuery] = useState("");
  const [zoomLabel, setZoomLabel] = useState(100);

  const places = useMemo(() => dataset.places.filter((place) => overlaps(place, filter)), [dataset.places, filter]);
  const selected = dataset.places.find((place) => place.id === selectedId) ?? null;

  useEffect(() => {
    if (focusPlaceId) setSelectedId(focusPlaceId);
  }, [focusPlaceId]);

  useEffect(() => {
    if (!mapNode.current || mapRef.current) return;
    const map = L.map(mapNode.current, {
      zoomControl: false,
      attributionControl: true,
      minZoom: 2,
      maxZoom: 16,
    });
    map.setView([39.5, -40], 3);
    L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}", {
      attribution: "Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap contributors",
      maxZoom: 16,
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;
    const syncZoom = () => setZoomLabel(Math.round((map.getZoom() / 4) * 100));
    map.on("zoomend", syncZoom);
    syncZoom();
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const layer = layerRef.current;
    if (!map || !layer) return;

    const draw = () => {
      if (!map.getCenter()) return;
      layer.clearLayers();
      const clusters = clusterPlaces(map, places);
      for (const cluster of clusters) {
        const marker = L.marker([cluster.lat, cluster.lng], {
          icon: L.divIcon({
            className: "place-marker-wrap",
            html: `<button class="place-marker" type="button"><span>${cluster.count}</span><em>${escapeHtml(cluster.label)}</em></button>`,
            iconSize: [120, 54],
            iconAnchor: [18, 18],
          }),
        });
        marker.on("click", () => {
          if (cluster.places.length === 1) {
            setSelectedId(cluster.places[0].id);
            setQuery("");
            map.panTo([cluster.places[0].lat, cluster.places[0].lng]);
            return;
          }
          const bounds = L.latLngBounds(cluster.places.map((place) => [place.lat, place.lng] as [number, number]));
          map.fitBounds(bounds.pad(0.35));
        });
        marker.addTo(layer);
      }
    };

    draw();
    map.on("zoomend moveend", draw);
    return () => {
      map.off("zoomend moveend", draw);
    };
  }, [places]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || places.length === 0) return;
    if (focusPlaceId) {
      const place = places.find((item) => item.id === focusPlaceId) ?? dataset.places.find((item) => item.id === focusPlaceId);
      if (place) {
        map.setView([place.lat, place.lng], 8);
        return;
      }
    }
    const bounds = L.latLngBounds(places.map((place) => [place.lat, place.lng] as [number, number]));
    map.fitBounds(bounds.pad(0.25));
  }, [filter, focusPlaceId, places, dataset.places]);

  const people = (selected?.personIds ?? [])
    .map((id) => personById(dataset, id))
    .filter((person): person is Person => Boolean(person))
    .filter((person) => person.name.toLowerCase().includes(query.toLowerCase()));
  const events = (selected?.eventIds ?? [])
    .map((id) => dataset.timeline.find((entry) => entry.id === id))
    .filter((entry): entry is NonNullable<typeof entry> => Boolean(entry))
    .filter((entry) => `${entry.title} ${entry.narrative}`.toLowerCase().includes(query.toLowerCase()));
  const artifactCount = selected
    ? dataset.artifacts.filter((artifact) => artifact.personIds.some((id) => selected.personIds.includes(id))).length
    : 0;

  return (
    <div className="places-view">
      <div ref={mapNode} className="map-canvas" />
      {selected ? (
        <aside className="side-panel place-panel">
          <div className="panel-toolbar">
            <button type="button" className="icon-btn" onClick={() => setSelectedId(null)} aria-label="Close place panel">
              ×
            </button>
          </div>
          <p className="eyebrow">
            {selected.region}, {selected.country}
          </p>
          <h2>{selected.name}</h2>
          <p className="person-life">
            {selected.yearStart ?? "?"}–{selected.yearEnd ?? "?"}
          </p>
          <p className="bio">{selected.description}</p>
          <div className="count-row">
            <span>{selected.personIds.length} {selected.personIds.length === 1 ? "person" : "people"}</span>
            <span>{selected.eventIds.length} {selected.eventIds.length === 1 ? "event" : "events"}</span>
            <span>{artifactCount} {artifactCount === 1 ? "artifact" : "artifacts"}</span>
          </div>
          <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Filter people and events" aria-label="Filter this place" />
          <h3>People</h3>
          <div className="family-list">
            {people.map((person) => (
              <button key={person.id} type="button" onClick={() => onSelectPerson(person)}>
                <span>
                  <strong>{person.name}</strong>
                  <em>{lifespan(person)}</em>
                </span>
              </button>
            ))}
          </div>
          <h3>Events</h3>
          <div className="family-list">
            {events.map((entry) => (
              <button key={entry.id} type="button" onClick={() => onOpenEvent(entry.id)}>
                <span>
                  <strong>{entry.title}</strong>
                  <em>{entry.dateDisplay}</em>
                </span>
              </button>
            ))}
          </div>
        </aside>
      ) : null}
      <div className="context-pill">
        <label className="pill-select">
          <select value={filter} onChange={(event) => setFilter(event.target.value as YearFilter)} aria-label="Year filter">
            <option value="all">All years</option>
            <option value="1700s">1700s</option>
            <option value="1800s">1800s</option>
            <option value="1900s">1900s–Present</option>
          </select>
        </label>
        <span className="pill-divider" />
        <button type="button" onClick={() => mapRef.current?.zoomOut()} aria-label="Zoom out">
          −
        </button>
        <span className="zoom-readout">{zoomLabel}%</span>
        <button type="button" onClick={() => mapRef.current?.zoomIn()} aria-label="Zoom in">
          +
        </button>
        <button
          type="button"
          onClick={() => {
            const map = mapRef.current;
            if (!map || places.length === 0) return;
            map.fitBounds(L.latLngBounds(places.map((place) => [place.lat, place.lng] as [number, number])).pad(0.25));
          }}
        >
          Fit
        </button>
      </div>
    </div>
  );
}

function clusterPlaces(map: L.Map, places: Place[]): Cluster[] {
  const remaining = [...places];
  const clusters: Cluster[] = [];
  const threshold = map.getZoom() >= 8 ? 28 : 56;
  while (remaining.length > 0) {
    const seed = remaining.shift()!;
    const group = [seed];
    const seedPoint = map.latLngToContainerPoint([seed.lat, seed.lng]);
    for (let index = remaining.length - 1; index >= 0; index -= 1) {
      const point = map.latLngToContainerPoint([remaining[index].lat, remaining[index].lng]);
      if (seedPoint.distanceTo(point) <= threshold) {
        group.push(remaining[index]);
        remaining.splice(index, 1);
      }
    }
    const lat = group.reduce((sum, place) => sum + place.lat, 0) / group.length;
    const lng = group.reduce((sum, place) => sum + place.lng, 0) / group.length;
    const count = group.reduce((sum, place) => sum + placeWeight(place), 0);
    const label = group.length === 1 ? group[0].name : clusterLabel(group);
    clusters.push({ id: group.map((place) => place.id).join("-"), lat, lng, places: group, count, label });
  }
  return clusters;
}

function clusterLabel(places: Place[]): string {
  const countries = new Set(places.map((place) => place.country));
  if (countries.size === 1) {
    const regions = new Set(places.map((place) => place.region));
    if (regions.size === 1) return places[0].region;
    return places[0].country;
  }
  return "Places";
}

function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => {
    const map: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
    return map[char] ?? char;
  });
}
