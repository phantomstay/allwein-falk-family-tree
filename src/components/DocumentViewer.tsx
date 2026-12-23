import { useEffect, useRef, useState } from "react";
import type { Dataset, Person } from "../types";
import { artifactImageSrc, isArtisticReconstruction, personById, safeHttpUrl } from "../lib/family";

interface DocumentViewerProps {
  dataset: Dataset;
  artifactId: string;
  onClose: () => void;
  onChange: (artifactId: string) => void;
  onSelectPerson: (person: Person) => void;
}

export function DocumentViewer({ dataset, artifactId, onClose, onChange, onSelectPerson }: DocumentViewerProps) {
  const index = Math.max(
    0,
    dataset.artifacts.findIndex((artifact) => artifact.id === artifactId),
  );
  const artifact = dataset.artifacts[index];
  const [zoom, setZoom] = useState(1);
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [infoOpen, setInfoOpen] = useState(true);
  const [textMode, setTextMode] = useState<"parsed" | "original">("parsed");
  const drag = useRef<{ x: number; y: number; ox: number; oy: number } | null>(null);
  const stageRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setZoom(1);
    setOffset({ x: 0, y: 0 });
    setTextMode(artifact?.parsedEnglishText ? "parsed" : "original");
  }, [artifactId, artifact?.parsedEnglishText]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
      if (event.key === "ArrowRight") step(1);
      if (event.key === "ArrowLeft") step(-1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  useEffect(() => {
    const stage = stageRef.current;
    if (!stage) return;
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const factor = event.deltaY > 0 ? 0.9 : 1.1;
      setZoom((value) => Math.min(4, Math.max(0.5, value * factor)));
    };
    stage.addEventListener("wheel", onWheel, { passive: false });
    return () => stage.removeEventListener("wheel", onWheel);
  }, [artifactId]);

  if (!artifact) return null;

  const step = (delta: number) => {
    const next = (index + delta + dataset.artifacts.length) % dataset.artifacts.length;
    onChange(dataset.artifacts[next].id);
  };

  const src = artifactImageSrc(artifact);
  const href = safeHttpUrl(artifact.sourceUrl);
  const reconstruction = isArtisticReconstruction(artifact);
  const showLangToggle = Boolean(
    artifact.originalLanguage &&
      artifact.parsedEnglishText &&
      artifact.originalLanguage.toLowerCase() !== "english",
  );
  const people = artifact.personIds
    .map((id) => personById(dataset, id))
    .filter((person): person is Person => Boolean(person));
  const bodyText =
    textMode === "parsed"
      ? artifact.parsedEnglishText || artifact.originalText || artifact.summary || "No transcription is recorded."
      : artifact.originalText || artifact.parsedEnglishText || artifact.summary || "No transcription is recorded.";

  return (
    <div className={infoOpen ? "viewer info-open" : "viewer"} role="dialog" aria-modal="true" aria-label={artifact.title}>
      <div className="viewer-top">
        <span>
          {String(index + 1).padStart(2, "0")} / {String(dataset.artifacts.length).padStart(2, "0")}
        </span>
        <div className="viewer-top-actions">
          <button type="button" className={infoOpen ? "icon-btn light is-on" : "icon-btn light"} onClick={() => setInfoOpen((open) => !open)} aria-label="Observations and parsed text">
            i
          </button>
          <button type="button" className="icon-btn light" onClick={onClose} aria-label="Close document viewer">
            ×
          </button>
        </div>
      </div>
      <button type="button" className="viewer-nav prev" onClick={() => step(-1)} aria-label="Previous artifact">
        ‹
      </button>
      <button type="button" className="viewer-nav next" onClick={() => step(1)} aria-label="Next artifact">
        ›
      </button>
      <div
        className="viewer-stage"
        ref={stageRef}
        onPointerDown={(event) => {
          drag.current = { x: event.clientX, y: event.clientY, ox: offset.x, oy: offset.y };
          (event.currentTarget as HTMLDivElement).setPointerCapture(event.pointerId);
        }}
        onPointerMove={(event) => {
          if (!drag.current) return;
          setOffset({
            x: drag.current.ox + (event.clientX - drag.current.x),
            y: drag.current.oy + (event.clientY - drag.current.y),
          });
        }}
        onPointerUp={() => {
          drag.current = null;
        }}
      >
        <div className="viewer-canvas" style={{ transform: `translate(${offset.x}px, ${offset.y}px) scale(${zoom})` }}>
          {src ? (
            <img src={src} alt={artifact.title} draggable={false} />
          ) : (
            <article className="paper-doc">
              <header>
                <span>{artifact.type}</span>
                <h2>{artifact.title}</h2>
                <p>
                  {artifact.date ?? "Date unknown"}
                  {artifact.location ? ` · ${artifact.location}` : ""}
                </p>
              </header>
              <pre>{artifact.originalText || artifact.summary || "The text of this record was not captured."}</pre>
            </article>
          )}
        </div>
      </div>
      {reconstruction ? (
        <div className="recon-banner" role="note">
          Artistic reconstruction — not an archival scan or photograph
        </div>
      ) : null}
      <div className="viewer-caption">
        <strong>{artifact.title}</strong>
        <span>{artifact.archiveCitation || artifact.summary}</span>
      </div>
      <div className="viewer-zoom">
        <button type="button" onClick={() => setZoom((value) => Math.max(0.5, value - 0.15))} aria-label="Zoom out">
          −
        </button>
        <span>{Math.round(zoom * 100)}%</span>
        <button type="button" onClick={() => setZoom((value) => Math.min(4, value + 0.15))} aria-label="Zoom in">
          +
        </button>
        <button
          type="button"
          onClick={() => {
            setZoom(1);
            setOffset({ x: 0, y: 0 });
          }}
        >
          Reset
        </button>
      </div>
      {infoOpen ? (
        <aside className="viewer-info">
          <p className="eyebrow">
            {artifact.date ?? "Undated"}
            {artifact.location ? ` · ${artifact.location}` : ""}
          </p>
          <h2>{artifact.title}</h2>
          {reconstruction ? <p className="recon-note">This image is an artistic reconstruction. It is not an archival scan or a photograph of the ship.</p> : null}
          <p>{artifact.summary}</p>
          {artifact.archiveCitation ? (
            <>
              <h3>Citation</h3>
              <p>{artifact.archiveCitation}</p>
            </>
          ) : null}
          <h3>Observations</h3>
          {artifact.observations.length === 0 ? <p className="muted">No separate observations are recorded.</p> : null}
          <ul>
            {artifact.observations.map((observation) => (
              <li key={observation}>{observation}</li>
            ))}
          </ul>
          <div className="parsed-head">
            <h3>Transcription</h3>
            {showLangToggle ? (
              <div className="lang-toggle">
                <button type="button" className={textMode === "parsed" ? "is-active" : ""} onClick={() => setTextMode("parsed")}>
                  English
                </button>
                <button type="button" className={textMode === "original" ? "is-active" : ""} onClick={() => setTextMode("original")}>
                  {artifact.originalLanguage}
                </button>
              </div>
            ) : null}
          </div>
          <p className="parsed-text">{bodyText}</p>
          {href ? (
            <a href={href} target="_blank" rel="noreferrer">
              Open source
            </a>
          ) : null}
          <h3>People</h3>
          <div className="pill-row">
            {people.map((person) => (
              <button key={person.id} type="button" className="person-pill" onClick={() => onSelectPerson(person)}>
                {person.name}
              </button>
            ))}
          </div>
        </aside>
      ) : null}
    </div>
  );
}
