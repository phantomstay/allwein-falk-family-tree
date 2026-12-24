import { useMemo, useState } from "react";
import { colorForPerson } from "../lib/branch";
import { displayName, isSharedAncestor, lifespan } from "../lib/family";
import { generationOf } from "../lib/lineage";
import { lifespanYears } from "../lib/years";
import type { Dataset, Person } from "../types";

interface LifespanViewProps {
  dataset: Dataset;
  selectedId: string | null;
  visibleIds: Set<string> | null;
  onSelect: (person: Person) => void;
}

type SortMode = "branch" | "birth";

const START = 1600;
const END = 2026;

export function LifespanView({ dataset, selectedId, visibleIds, onSelect }: LifespanViewProps) {
  const [sort, setSort] = useState<SortMode>("branch");
  const [zoom, setZoom] = useState(1);
  const [hover, setHover] = useState<{ person: Person; x: number; y: number } | null>(null);

  const rows = useMemo(() => {
    const people = dataset.people.filter((person) => {
      if (visibleIds && !visibleIds.has(person.id)) return false;
      return Boolean(lifespanYears(person));
    });
    return people.sort((a, b) => {
      if (sort === "birth") return (lifespanYears(a)?.start ?? 0) - (lifespanYears(b)?.start ?? 0) || a.name.localeCompare(b.name);
      const branch = (a.branch || "").localeCompare(b.branch || "");
      if (branch) return branch;
      return generationOf(a) - generationOf(b) || (lifespanYears(a)?.start ?? 0) - (lifespanYears(b)?.start ?? 0);
    });
  }, [dataset.people, sort, visibleIds]);

  const width = Math.round(1100 * zoom);
  const rowH = 18;
  const left = 36;
  const chartW = width - 250;
  const height = Math.max(480, rows.length * rowH + 48);
  const xFor = (year: number) => left + ((year - START) / (END - START)) * chartW;
  const ticks = [];
  for (let year = START; year <= END; year += 50) ticks.push(year);

  return (
    <div className="lifespan-view">
      <div className="lifespan-toolbar">
        <div className="inline-pills">
          <button type="button" className={sort === "branch" ? "is-active" : ""} onClick={() => setSort("branch")}>
            Branch
          </button>
          <button type="button" className={sort === "birth" ? "is-active" : ""} onClick={() => setSort("birth")}>
            Birth year
          </button>
        </div>
        <label>
          Zoom
          <input type="range" min={1} max={3} step={0.1} value={zoom} onChange={(event) => setZoom(Number(event.target.value))} />
        </label>
      </div>
      <div className="lifespan-scroll">
        <svg className="lifespan-svg" viewBox={`0 0 ${width} ${height}`} width={width} height={height} role="img" aria-label="Ancestor lifespan timeline">
          {ticks.map((year) => (
            <g key={year}>
              <line x1={xFor(year)} y1={28} x2={xFor(year)} y2={height} className="lifespan-tick" />
              <text x={xFor(year)} y={18} textAnchor="middle" className="lifespan-year">
                {year}
              </text>
            </g>
          ))}
          {rows.map((person, index) => {
            const span = lifespanYears(person);
            if (!span) return null;
            const y = 36 + index * rowH;
            const x = xFor(Math.max(START, span.start));
            const w = Math.max(3, xFor(Math.min(END, span.end)) - x);
            const recent = span.start >= 1850;
            return (
              <g
                key={person.id}
                className={`lifespan-row${person.id === selectedId ? " is-selected" : ""}`}
                onPointerEnter={(event) => setHover({ person, x: event.clientX, y: event.clientY })}
                onPointerMove={(event) => setHover({ person, x: event.clientX, y: event.clientY })}
                onPointerLeave={() => setHover(null)}
                onClick={() => onSelect(person)}
              >
                <rect x={x} y={y} width={w} height={11} rx={3} fill={colorForPerson(person)} stroke={isSharedAncestor(person) ? "#1f1e1c" : "transparent"} />
                {recent ? (
                  <text x={Math.min(width - 8, x + w + 6)} y={y + 10} className="lifespan-label">
                    {displayName(person)}
                  </text>
                ) : null}
              </g>
            );
          })}
        </svg>
      </div>
      {hover ? (
        <div className="fan-tooltip" style={{ left: hover.x + 14, top: hover.y + 14 }}>
          <strong>{displayName(hover.person)}</strong>
          <span>{lifespan(hover.person)}</span>
        </div>
      ) : null}
    </div>
  );
}
