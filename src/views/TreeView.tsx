import { useEffect, useMemo, useRef, useState } from "react";
import type { Dataset, Person } from "../types";
import { BRANCH_MUST_READ_COLORS, confidenceLabel, confidenceReason, displayName, isMustRead, isSharedAncestor, isUncertain, lifespan, relationshipsFor, sharedAncestorLabel } from "../lib/family";
import { FAN_SIZE, FanChart, type FanHover } from "./FanChart";

interface TreeViewProps {
  dataset: Dataset;
  selectedId: string | null;
  focusToken: number;
  visibleIds?: Set<string> | null;
  onSelect: (person: Person) => void;
}

export function TreeView({ dataset, selectedId, focusToken, visibleIds = null, onSelect }: TreeViewProps) {
  const stageRef = useRef<HTMLDivElement>(null);
  const maxAvailableGeneration = useMemo(() => {
    const deepest = dataset.people.reduce((max, person) => {
      const numbers = person.ahnenNumbers?.length ? person.ahnenNumbers : person.ahnenNumber ? [person.ahnenNumber] : [];
      const personMax = numbers.reduce((inner, ahnen) => Math.max(inner, Math.floor(Math.log2(ahnen)) + 1), person.generation || 1);
      return Math.max(max, personMax);
    }, 10);
    return Math.max(10, deepest);
  }, [dataset.people]);
  const [maxGeneration, setMaxGeneration] = useState(maxAvailableGeneration);
  const [scale, setScale] = useState(1);
  const [fitScale, setFitScale] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [hover, setHover] = useState<FanHover | null>(null);
  const drag = useRef<{ x: number; y: number; ox: number; oy: number } | null>(null);
  const pointers = useRef(new Map<number, { x: number; y: number }>());
  const pinch = useRef<{ distance: number; scale: number } | null>(null);
  const scaleRef = useRef(scale);
  const fitRef = useRef(fitScale);
  const offsetRef = useRef(offset);
  scaleRef.current = scale;
  fitRef.current = fitScale;
  offsetRef.current = offset;

  const fit = () => {
    const stage = stageRef.current;
    if (!stage) return;
    const rect = stage.getBoundingClientRect();
    const next = Math.min((rect.width - 48) / FAN_SIZE.width, (rect.height - 36) / FAN_SIZE.height);
    const fitted = Math.max(0.18, next);
    const bottomPad = rect.width <= 800 ? 176 : 78;
    setFitScale(fitted);
    setScale(fitted);
    setOffset({
      x: (rect.width - FAN_SIZE.width * fitted) / 2,
      y: rect.height - FAN_SIZE.height * fitted - bottomPad,
    });
  };

  useEffect(() => {
    fit();
    const onResize = () => fit();
    window.addEventListener("resize", onResize);
    const stage = stageRef.current;
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const factor = event.deltaY > 0 ? 0.92 : 1.08;
      zoomAt(scaleRef.current * factor, event.clientX, event.clientY);
    };
    stage?.addEventListener("wheel", onWheel, { passive: false });
    return () => {
      window.removeEventListener("resize", onResize);
      stage?.removeEventListener("wheel", onWheel);
    };
  }, []);

  useEffect(() => {
    if (!selectedId || focusToken === 0) return;
    const stage = stageRef.current;
    if (!stage) return;
    const person = dataset.people.find((item) => item.id === selectedId);
    const ahnen = person?.ahnenNumber;
    if (!ahnen) return;
    const generation = Math.floor(Math.log2(ahnen)) + 1;
    if (generation > maxGeneration) setMaxGeneration(generation);
    const count = 2 ** (generation - 1);
    const index = ahnen - count;
    const span = 180 / count;
    const mid = generation === 1 ? 90 : 180 - (index + 0.5) * span;
    const rings = Math.max(1, maxGeneration - 1);
    const thickness = (FAN_SIZE.maxR - 86) / rings;
    const radius = generation === 1 ? 40 : 86 + (generation - 2) * thickness + thickness / 2;
    const radians = (mid * Math.PI) / 180;
    const x = FAN_SIZE.cx + radius * Math.cos(radians);
    const y = FAN_SIZE.cy - radius * Math.sin(radians);
    const rect = stage.getBoundingClientRect();
    const nextScale = Math.max(scale, fitScale * 1.35);
    setScale(nextScale);
    setOffset({
      x: rect.width / 2 - x * nextScale,
      y: rect.height / 2 - y * nextScale,
    });
  }, [focusToken, maxGeneration]);

  const zoomAt = (nextScale: number, clientX: number, clientY: number) => {
    const stage = stageRef.current;
    if (!stage) return;
    const rect = stage.getBoundingClientRect();
    const currentScale = scaleRef.current;
    const currentOffset = offsetRef.current;
    const clamped = Math.min(fitRef.current * 8, Math.max(fitRef.current * 0.35, nextScale));
    const px = clientX - rect.left;
    const py = clientY - rect.top;
    const worldX = (px - currentOffset.x) / currentScale;
    const worldY = (py - currentOffset.y) / currentScale;
    const nextOffset = {
      x: px - worldX * clamped,
      y: py - worldY * clamped,
    };
    scaleRef.current = clamped;
    offsetRef.current = nextOffset;
    setScale(clamped);
    setOffset(nextOffset);
  };

  const percent = Math.round((scale / fitScale) * 100);

  const selected = useMemo(
    () => dataset.people.find((person) => person.id === selectedId) ?? null,
    [dataset.people, selectedId],
  );

  return (
    <div className="tree-view">
      <div
        ref={stageRef}
        className="fan-stage"
        onPointerDown={(event) => {
          pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
          if (pointers.current.size === 1) {
            drag.current = { x: event.clientX, y: event.clientY, ox: offset.x, oy: offset.y };
          }
          if (pointers.current.size === 2) {
            const pts = [...pointers.current.values()];
            const distance = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
            pinch.current = { distance, scale };
            drag.current = null;
          }
        }}
        onPointerMove={(event) => {
          if (!pointers.current.has(event.pointerId)) return;
          pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
          if (pointers.current.size === 2 && pinch.current) {
            const pts = [...pointers.current.values()];
            const distance = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
            const midX = (pts[0].x + pts[1].x) / 2;
            const midY = (pts[0].y + pts[1].y) / 2;
            zoomAt(pinch.current.scale * (distance / pinch.current.distance), midX, midY);
            return;
          }
          if (!drag.current) return;
          const moved = Math.hypot(event.clientX - drag.current.x, event.clientY - drag.current.y);
          if (moved < 5) return;
          if (!(event.currentTarget as HTMLDivElement).hasPointerCapture(event.pointerId)) {
            (event.currentTarget as HTMLDivElement).setPointerCapture(event.pointerId);
          }
          setOffset({
            x: drag.current.ox + (event.clientX - drag.current.x),
            y: drag.current.oy + (event.clientY - drag.current.y),
          });
        }}
        onPointerUp={(event) => {
          pointers.current.delete(event.pointerId);
          if (pointers.current.size < 2) pinch.current = null;
          drag.current = null;
        }}
        onPointerCancel={(event) => {
          pointers.current.delete(event.pointerId);
          drag.current = null;
          pinch.current = null;
        }}
      >
        <div
          className="fan-transform"
          style={{ transform: `translate(${offset.x}px, ${offset.y}px) scale(${scale})` }}
        >
          <FanChart
            dataset={dataset}
            maxGeneration={maxGeneration}
            scale={scale}
            selectedId={selectedId}
            hoverAhnen={hover?.ahnen ?? null}
            visibleIds={visibleIds}
            onHover={setHover}
            onSelect={(person) => onSelect(person)}
          />
        </div>
      </div>

      {hover ? (
        <div className="fan-tooltip" style={{ left: hover.x + 14, top: hover.y + 14 }}>
          <strong>{displayName(hover.person)}</strong>
          <span>
            {lifespan(hover.person)} · {relationshipsFor(hover.person).join(" · ")}
          </span>
          {isSharedAncestor(hover.person) ? <em>{sharedAncestorLabel(hover.person)}</em> : null}
          {isMustRead(hover.person) ? <em className="tooltip-must-read">Must-read story</em> : null}
          {isUncertain(hover.person) ? (
            <em className="tooltip-warn">
              ⚠ {confidenceLabel(hover.person)} · {confidenceReason(hover.person)}
            </em>
          ) : null}
        </div>
      ) : null}
      <p className="tree-legend">
        <span className="legend-item">
          <span className="legend-swatches" aria-hidden="true">
            <i className="legend-swatch" style={{ background: BRANCH_MUST_READ_COLORS.paternal }} />
            <i className="legend-swatch" style={{ background: BRANCH_MUST_READ_COLORS.arnold }} />
            <i className="legend-swatch" style={{ background: BRANCH_MUST_READ_COLORS.falk }} />
            <i className="legend-swatch" style={{ background: BRANCH_MUST_READ_COLORS.hartman }} />
          </span>
          Darker tone = Must-read story
        </span>
        <span className="legend-item">
          <i className="legend-swatch amber" aria-hidden="true" />
          Amber mark: this ancestor is not fully verified
        </span>
      </p>

      <div className="context-pill">
        <label className="pill-select">
          <select value={maxGeneration} onChange={(event) => setMaxGeneration(Number(event.target.value))} aria-label="Generations">
            {Array.from({ length: maxAvailableGeneration }, (_, index) => index + 1).map((generation) => (
              <option key={generation} value={generation}>
                {generation} generations
              </option>
            ))}
          </select>
        </label>
        <span className="pill-divider" />
        <button type="button" onClick={() => zoomAt(scale / 1.15, window.innerWidth / 2, window.innerHeight / 2)} aria-label="Zoom out">
          −
        </button>
        <span className="zoom-readout">{percent}%</span>
        <button type="button" onClick={() => zoomAt(scale * 1.15, window.innerWidth / 2, window.innerHeight / 2)} aria-label="Zoom in">
          +
        </button>
        <button type="button" onClick={fit} aria-label="Fit tree">
          Fit
        </button>
        <button
          type="button"
          onClick={() => {
            if (document.fullscreenElement) void document.exitFullscreen();
            else void document.documentElement.requestFullscreen();
          }}
          aria-label="Fullscreen"
        >
          ⛶
        </button>
      </div>
      {selected ? <span className="sr-only">Selected {selected.name}</span> : null}
    </div>
  );
}
