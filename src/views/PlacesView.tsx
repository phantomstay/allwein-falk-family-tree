import { useEffect, useMemo, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { colorForPerson } from "../lib/branch";
import { displayName, personById, publicUrl } from "../lib/family";
import {
  curvePoints,
  geocodeFromDataset,
  isEuropean,
  isPennsylvania,
  mappedEventsFor,
  type GeoPoint,
} from "../lib/geocode";
import { birthYearOf } from "../lib/years";
import type { Dataset, Person } from "../types";

maplibregl.setWorkerUrl(publicUrl("maplibre-gl-worker.mjs"));

interface PlacesViewProps {
  dataset: Dataset;
  visibleIds: Set<string> | null;
  selectedId: string | null;
  onSelectPerson: (person: Person) => void;
}

interface PlotPerson {
  person: Person;
  point: GeoPoint;
  year: number | null;
}

interface Arc {
  id: string;
  from: GeoPoint;
  to: GeoPoint;
  year: number | null;
  color: string;
}

const STYLE_URL = "https://tiles.openfreemap.org/styles/positron";
const ATTRIBUTION = "OpenFreeMap · OpenMapTiles · Data from OpenStreetMap";

function project(point: GeoPoint, width: number, height: number): [number, number] {
  const minLng = -90;
  const maxLng = 30;
  const minLat = 24;
  const maxLat = 60;
  const x = ((point.lng - minLng) / (maxLng - minLng)) * width;
  const y = ((maxLat - point.lat) / (maxLat - minLat)) * height;
  return [x, y];
}

export function PlacesView({ dataset, visibleIds, selectedId, onSelectPerson }: PlacesViewProps) {
  const mapNode = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [failed, setFailed] = useState(false);
  const people = useMemo(
    () => dataset.people.filter((person) => !visibleIds || visibleIds.has(person.id)),
    [dataset.people, visibleIds],
  );
  const plots = useMemo(() => {
    const items: PlotPerson[] = [];
    for (const person of people) {
      const point = geocodeFromDataset(dataset, person.birthPlace) ?? geocodeFromDataset(dataset, person.deathPlace);
      if (!point) continue;
      items.push({ person, point, year: birthYearOf(person) });
    }
    return items;
  }, [dataset, people]);
  const years = plots.map((item) => item.year).filter((year): year is number => year != null);
  const earliest = years.length ? Math.min(...years) : 1650;
  const latest = new Date().getFullYear();
  const [year, setYear] = useState(latest);
  const [playing, setPlaying] = useState(false);

  const arcs = useMemo(() => {
    const items: Arc[] = [];
    for (const person of people) {
      const childPoint = geocodeFromDataset(dataset, person.birthPlace);
      if (!childPoint) continue;
      for (const parentId of person.parentIds) {
        const parent = personById(dataset, parentId);
        if (!parent || (visibleIds && !visibleIds.has(parent.id))) continue;
        const parentPoint = geocodeFromDataset(dataset, parent.birthPlace) ?? geocodeFromDataset(dataset, parent.deathPlace);
        if (!parentPoint) continue;
        if (Math.hypot(parentPoint.lat - childPoint.lat, parentPoint.lng - childPoint.lng) < 0.15) continue;
        items.push({
          id: `${parent.id}-${person.id}`,
          from: parentPoint,
          to: childPoint,
          year: birthYearOf(person),
          color: colorForPerson(person),
        });
      }
      const deathPoint = geocodeFromDataset(dataset, person.deathPlace);
      if (childPoint && deathPoint && isEuropean(childPoint) && isPennsylvania(deathPoint)) {
        items.push({
          id: `${person.id}-migrate`,
          from: childPoint,
          to: deathPoint,
          year: birthYearOf(person),
          color: colorForPerson(person),
        });
      }
    }
    return items;
  }, [dataset, people, visibleIds]);

  const visiblePlots = plots.filter((item) => item.year == null || item.year <= year);
  const visibleArcs = arcs.filter((item) => item.year == null || item.year <= year);
  const extraEvents = useMemo(() => mappedEventsFor(dataset, people).filter((event) => event.kind !== "birth"), [dataset, people]);

  useEffect(() => {
    if (!playing) return;
    const timer = window.setInterval(() => {
      setYear((current) => {
        if (current >= latest) {
          setPlaying(false);
          return latest;
        }
        return current + 2;
      });
    }, 80);
    return () => window.clearInterval(timer);
  }, [latest, playing]);

  useEffect(() => {
    if (failed || !mapNode.current || mapRef.current) return;
    let cancelled = false;
    try {
      const map = new maplibregl.Map({
        container: mapNode.current,
        style: STYLE_URL,
        center: [-40, 42],
        zoom: 2.4,
        attributionControl: { compact: true, customAttribution: ATTRIBUTION },
      });
      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
      const failTimer = window.setTimeout(() => {
        if (!cancelled && !map.isStyleLoaded()) setFailed(true);
      }, 8000);
      map.on("load", () => {
        window.clearTimeout(failTimer);
        if (cancelled) return;
        map.addSource("migration", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        map.addLayer({
          id: "migration-lines",
          type: "line",
          source: "migration",
          paint: { "line-color": ["get", "color"], "line-width": 1.4, "line-opacity": 0.55 },
        });
      });
      mapRef.current = map;
    } catch {
      setFailed(true);
    }
    return () => {
      cancelled = true;
      markersRef.current.forEach((marker) => marker.remove());
      markersRef.current = [];
      mapRef.current?.remove();
      mapRef.current = null;
    };
  }, [failed]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || failed) return;
    const draw = () => {
      markersRef.current.forEach((marker) => marker.remove());
      markersRef.current = [];
      for (const plot of visiblePlots) {
        const el = document.createElement("button");
        el.type = "button";
        el.className = `map-dot${plot.person.id === selectedId ? " is-selected" : ""}`;
        el.style.background = colorForPerson(plot.person);
        el.title = displayName(plot.person);
        el.addEventListener("click", (event) => {
          event.stopPropagation();
          onSelectPerson(plot.person);
        });
        const marker = new maplibregl.Marker({ element: el }).setLngLat([plot.point.lng, plot.point.lat]).addTo(map);
        markersRef.current.push(marker);
      }
      const source = map.getSource("migration") as maplibregl.GeoJSONSource | undefined;
      if (source) {
        source.setData({
          type: "FeatureCollection",
          features: visibleArcs.map((arc) => ({
            type: "Feature",
            properties: { color: arc.color },
            geometry: { type: "LineString", coordinates: curvePoints(arc.from, arc.to) },
          })),
        });
      }
    };
    if (map.isStyleLoaded()) draw();
    else map.once("load", draw);
  }, [failed, onSelectPerson, selectedId, visibleArcs, visiblePlots]);

  return (
    <div className="places-view migration-view">
      {failed ? (
        <svg className="fallback-map" viewBox="0 0 1000 560" role="img" aria-label="Ancestor places">
          <rect width="1000" height="560" fill="#d7e4ea" />
          <path d="M70 90 C140 70, 250 80, 310 130 C360 175, 340 250, 300 310 C270 360, 250 430, 210 470 C160 430, 120 360, 90 280 C60 210, 40 140, 70 90 Z" fill="#f4efe4" stroke="#c9bfae" />
          <path d="M430 120 C500 80, 620 90, 700 140 C760 180, 780 250, 740 310 C700 360, 640 390, 580 400 C520 390, 470 340, 450 280 C430 220, 400 160, 430 120 Z" fill="#f4efe4" stroke="#c9bfae" />
          <text x="24" y="32" className="fallback-label">
            North America & Europe
          </text>
          {visibleArcs.map((arc) => {
            const points = curvePoints(arc.from, arc.to).map((coord) => project({ ...arc.from, lng: coord[0], lat: coord[1] }, 1000, 560));
            return <polyline key={arc.id} points={points.map((point) => point.join(",")).join(" ")} fill="none" stroke={arc.color} strokeWidth="1.4" opacity="0.7" />;
          })}
          {visiblePlots.map((plot) => {
            const [x, y] = project(plot.point, 1000, 560);
            return (
              <circle
                key={plot.person.id}
                cx={x}
                cy={y}
                r={plot.person.id === selectedId ? 6 : 4}
                fill={colorForPerson(plot.person)}
                stroke="#fff"
                onClick={() => onSelectPerson(plot.person)}
              />
            );
          })}
        </svg>
      ) : (
        <div ref={mapNode} className="map-canvas" />
      )}
      <div className="playback-bar">
        <button
          type="button"
          className="solid-btn"
          onClick={() => {
            if (year >= latest) setYear(earliest);
            setPlaying((value) => !value);
          }}
        >
          {playing ? "Pause" : "Play"}
        </button>
        <label>
          Play the years from {earliest} to today
          <input
            type="range"
            min={earliest}
            max={latest}
            value={year}
            onChange={(event) => {
              setPlaying(false);
              setYear(Number(event.target.value));
            }}
          />
        </label>
        <strong>{year}</strong>
        <span className="muted">{visiblePlots.length} ancestors · {extraEvents.length} later places</span>
      </div>
    </div>
  );
}
