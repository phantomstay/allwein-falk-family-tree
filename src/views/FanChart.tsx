import { useMemo } from "react";
import type { Dataset, Person } from "../types";
import {
  BRANCH_COLORS,
  BRANCH_MUST_READ_COLORS,
  MUST_READ_INK,
  MUST_READ_INK_MUTED,
  chartName,
  confidenceReason,
  isMustRead,
  isSharedAncestor,
  isUncertain,
  lifespan,
  quarterForAhnen,
  slotPersonMap,
} from "../lib/family";

const CX = 800;
const CY = 860;
const ROOT_R = 86;
const MAX_R = 790;

function polar(radius: number, degrees: number): [number, number] {
  const radians = (degrees * Math.PI) / 180;
  return [CX + radius * Math.cos(radians), CY - radius * Math.sin(radians)];
}

function wedgePath(r0: number, r1: number, a0: number, a1: number): string {
  const large = a0 - a1 > 180 ? 1 : 0;
  const [x0, y0] = polar(r1, a0);
  const [x1, y1] = polar(r1, a1);
  const [x2, y2] = polar(r0, a1);
  const [x3, y3] = polar(r0, a0);
  if (r0 <= 0) {
    return `M ${CX} ${CY} L ${x0} ${y0} A ${r1} ${r1} 0 ${large} 0 ${x1} ${y1} Z`;
  }
  return `M ${x0} ${y0} A ${r1} ${r1} 0 ${large} 0 ${x1} ${y1} L ${x2} ${y2} A ${r0} ${r0} 0 ${large} 1 ${x3} ${y3} Z`;
}

function ringBounds(generation: number, maxGeneration: number): [number, number] {
  if (generation === 1) return [0, ROOT_R];
  const rings = Math.max(1, maxGeneration - 1);
  const thickness = (MAX_R - ROOT_R) / rings;
  const inner = ROOT_R + (generation - 2) * thickness;
  return [inner, inner + thickness];
}

export interface FanHover {
  person: Person;
  ahnen: number;
  x: number;
  y: number;
}

interface FanChartProps {
  dataset: Dataset;
  maxGeneration: number;
  scale: number;
  selectedId: string | null;
  hoverAhnen: number | null;
  visibleIds?: Set<string> | null;
  onHover: (hover: FanHover | null) => void;
  onSelect: (person: Person, ahnen: number) => void;
}

export function FanChart({
  dataset,
  maxGeneration,
  scale,
  selectedId,
  hoverAhnen,
  visibleIds = null,
  onHover,
  onSelect,
}: FanChartProps) {
  const slots = useMemo(() => slotPersonMap(dataset), [dataset]);

  const wedges = useMemo(() => {
    const items: Array<{
      ahnen: number;
      generation: number;
      path: string;
      person: Person | undefined;
      labelX: number;
      labelY: number;
      chord: number;
      quarter: ReturnType<typeof quarterForAhnen>;
    }> = [];

    for (let generation = 1; generation <= maxGeneration; generation += 1) {
      const count = 2 ** (generation - 1);
      const span = 180 / count;
      const [r0, r1] = ringBounds(generation, maxGeneration);
      for (let index = 0; index < count; index += 1) {
        const ahnen = count + index;
        const a0 = 180 - index * span;
        const a1 = 180 - (index + 1) * span;
        const mid = (a0 + a1) / 2;
        const midR = generation === 1 ? ROOT_R * 0.48 : generation === 2 ? r0 + (r1 - r0) * 0.62 : (r0 + r1) / 2;
        const [labelX, labelY] = polar(midR, generation === 1 ? 90 : mid);
        const chord = generation === 1 ? ROOT_R * 1.6 : midR * ((span * Math.PI) / 180);
        items.push({
          ahnen,
          generation,
          path: generation === 1 ? wedgePath(0, ROOT_R, 180, 0) : wedgePath(r0, r1, a0, a1),
          person: (() => {
            const found = slots.get(ahnen);
            if (!found) return undefined;
            if (visibleIds && !visibleIds.has(found.id)) return undefined;
            return found;
          })(),
          labelX,
          labelY,
          chord,
          quarter: quarterForAhnen(ahnen),
        });
      }
    }
    return items;
  }, [maxGeneration, slots, visibleIds]);

  const selectedWedgeCount = useMemo(
    () => (selectedId ? wedges.filter((wedge) => wedge.person?.id === selectedId).length : 0),
    [selectedId, wedges],
  );
  const pulseShared = selectedWedgeCount > 1;
  const pulseWedges = pulseShared ? wedges.filter((wedge) => wedge.person?.id === selectedId) : [];

  return (
    <svg className="fan-svg" viewBox="0 0 1600 900" width="1600" height="900" role="img" aria-label="Ancestor fan chart">
      <path d={`M ${CX - MAX_R} ${CY} A ${MAX_R} ${MAX_R} 0 0 1 ${CX + MAX_R} ${CY}`} className="fan-baseline" />
      {wedges.map((wedge) => {
        const filled = Boolean(wedge.person);
        const selected = wedge.person?.id === selectedId;
        const pulsing = pulseShared && selected;
        const hovered = hoverAhnen === wedge.ahnen;
        const mustRead = Boolean(wedge.person && isMustRead(wedge.person));
        const fill = filled
          ? mustRead
            ? BRANCH_MUST_READ_COLORS[wedge.quarter]
            : BRANCH_COLORS[wedge.quarter]
          : BRANCH_COLORS.empty;
        return (
          <path
            key={wedge.ahnen}
            d={wedge.path}
            fill={hovered && filled && !pulsing ? "#1F1E1C" : fill}
            stroke={
              pulsing
                ? "#FFFFFF"
                : selected
                  ? mustRead
                    ? MUST_READ_INK
                    : "#1F1E1C"
                  : "rgba(31,30,28,0.10)"
            }
            strokeWidth={pulsing ? 2.4 : selected ? 1.8 : 0.6}
            className={
              filled
                ? `fan-wedge is-filled${mustRead ? " is-must-read" : ""}${selected ? " is-selected" : ""}${pulsing ? " is-shared-pulse" : ""}`
                : "fan-wedge"
            }
            data-ahnen={wedge.ahnen}
            data-person-id={wedge.person?.id}
            onPointerEnter={(event) => {
              if (!wedge.person) return;
              onHover({
                person: wedge.person,
                ahnen: wedge.ahnen,
                x: event.clientX,
                y: event.clientY,
              });
            }}
            onPointerMove={(event) => {
              if (!wedge.person) return;
              onHover({
                person: wedge.person,
                ahnen: wedge.ahnen,
                x: event.clientX,
                y: event.clientY,
              });
            }}
            onPointerLeave={() => onHover(null)}
            onClick={(event) => {
              event.stopPropagation();
              if (wedge.person) onSelect(wedge.person, wedge.ahnen);
            }}
          />
        );
      })}
      {pulseWedges.map((wedge) => (
        <g
          key={`pulse-${wedge.ahnen}`}
          className="fan-shared-pulse"
          data-pulse-ahnen={wedge.ahnen}
          pointerEvents="none"
        >
          <path d={wedge.path} className="fan-shared-pulse-dark" />
          <path d={wedge.path} className="fan-shared-pulse-bright" />
          <path d={wedge.path} className="fan-shared-pulse-ring" />
        </g>
      ))}
      {wedges.map((wedge) => {
        if (!wedge.person) return null;
        const hovered = hoverAhnen === wedge.ahnen;
        const pulsing = pulseShared && wedge.person.id === selectedId;
        const mustRead = isMustRead(wedge.person);
        const screenChord = wedge.chord * scale;
        const fontSize = wedge.generation <= 2 ? 15 : wedge.generation <= 5 ? 11 : wedge.generation <= 8 ? 9 : 8;
        const label = fittedFanLabel(wedge.person.name, wedge.generation, screenChord, fontSize, mustRead);
        const needed = labelWidth(label, fontSize, mustRead);
        const showName = wedge.generation === 1 || (wedge.generation === 2 ? screenChord > 240 : screenChord > needed);
        const showYears = screenChord > needed + 18;
        const showShared = isSharedAncestor(wedge.person) && screenChord > needed + 28;
        const warnX = wedge.labelX + (showName ? Math.min(48, label.length * 3.4) : 0);
        const pulseLabel = pulsing && !hovered;
        return (
          <g key={`label-${wedge.ahnen}`}>
            {showName ? (
              <text
                x={wedge.labelX}
                y={wedge.labelY - (showYears ? 5 : 0)}
                textAnchor="middle"
                className={
                  hovered
                    ? "fan-label is-hot"
                    : pulseLabel
                      ? "fan-label is-shared-pulse"
                      : mustRead
                        ? "fan-label is-must-read"
                        : "fan-label"
                }
                style={{
                  fontSize,
                  fill: !hovered && !pulseLabel && mustRead ? MUST_READ_INK : undefined,
                  ...(!hovered && !pulseLabel && mustRead ? MUST_READ_LABEL_STROKE : {}),
                }}
              >
                {wedge.generation === 1 ? "Luke Allwein" : label}
              </text>
            ) : null}
            {showYears ? (
              <text
                x={wedge.labelX}
                y={wedge.labelY + 9}
                textAnchor="middle"
                className={
                  hovered
                    ? "fan-years is-hot"
                    : pulseLabel
                      ? "fan-years is-shared-pulse"
                      : mustRead
                        ? "fan-years is-must-read"
                        : "fan-years"
                }
                style={
                  !hovered && !pulseLabel && mustRead
                    ? { fill: MUST_READ_INK_MUTED, ...MUST_READ_LABEL_STROKE }
                    : undefined
                }
              >
                {lifespan(wedge.person)}
              </text>
            ) : null}
            {showShared ? (
              <text
                x={wedge.labelX}
                y={wedge.labelY + 20}
                textAnchor="middle"
                className={
                  hovered
                    ? "fan-shared is-hot"
                    : pulseLabel
                      ? "fan-shared is-shared-pulse"
                      : mustRead
                        ? "fan-shared is-must-read"
                        : "fan-shared"
                }
                style={
                  !hovered && !pulseLabel && mustRead
                    ? { fill: MUST_READ_INK_MUTED, ...MUST_READ_LABEL_STROKE }
                    : undefined
                }
              >
                {wedge.person.branch === "both" ? "both lines" : "shared"}
              </text>
            ) : null}
            {isUncertain(wedge.person) ? (
              <g
                className={mustRead ? "fan-warn is-on-dark" : "fan-warn"}
                onPointerEnter={(event) => {
                  event.stopPropagation();
                  onHover({
                    person: wedge.person!,
                    ahnen: wedge.ahnen,
                    x: event.clientX,
                    y: event.clientY,
                  });
                }}
                onClick={(event) => {
                  event.stopPropagation();
                  onSelect(wedge.person!, wedge.ahnen);
                }}
              >
                <circle cx={warnX} cy={wedge.labelY - (showName ? 8 : 0)} r={showName ? 7.5 : 6.5} />
                <text x={warnX} y={wedge.labelY - (showName ? 4.5 : -3.5)} textAnchor="middle">
                  !
                </text>
                <title>{`${confidenceLabelSafe(wedge.person)}: ${confidenceReason(wedge.person)}`}</title>
              </g>
            ) : null}
          </g>
        );
      })}
    </svg>
  );
}

const MUST_READ_LABEL_STROKE = {
  paintOrder: "stroke fill",
  stroke: "rgba(31, 30, 28, 0.78)",
  strokeWidth: 2.6,
  strokeLinejoin: "round" as const,
};

function fanLabel(name: string, generation: number): string {
  const label = chartName(name);
  if (generation < 6) return label;
  const parts = label.split(" ").filter(Boolean);
  return parts[parts.length - 1] || label;
}

function labelWidth(label: string, fontSize: number, mustRead: boolean): number {
  return Math.max(72, label.length * fontSize * (mustRead ? 0.78 : 0.68));
}

function fittedFanLabel(
  name: string,
  generation: number,
  screenChord: number,
  fontSize: number,
  mustRead: boolean,
): string {
  const label = fanLabel(name, generation);
  if (!mustRead || generation === 1) return label;
  if (screenChord > labelWidth(label, fontSize, true)) return label;
  const parts = label.split(" ").filter(Boolean);
  return parts[parts.length - 1] || label;
}

function confidenceLabelSafe(person: Person): string {
  return person.confidence === "probable" ? "Uncertain" : person.confidence;
}

export const FAN_SIZE = { width: 1600, height: 900, cx: CX, cy: CY, maxR: MAX_R };
