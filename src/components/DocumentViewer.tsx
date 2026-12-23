import { useEffect, useState } from "react";
import type { Dataset, Person } from "../types";
import { artifactImageSrc, personById, safeHttpUrl } from "../lib/family";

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
  const [infoOpen, setInfoOpen] = useState(true);
  const [textMode, setTextMode] = useState<"parsed" | "original">("parsed");

  useEffect(() => {
    setZoom(1);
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

  if (!artifact) return null;

  const step = (delta: number) => {
    const next = (index + delta + dataset.artifacts.length) % dataset.artifacts.length;
    onChange(dataset.artifacts[next].id);
  };

  const src = artifactImageSrc(artifact);
  const href = safeHttpUrl(artifact.sourceUrl);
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
      <div className="viewer-stage">
        <div className="viewer-canvas" style={{ transform: `scale(${zoom})` }}>
          {src ? (
            <img src={src} alt={artifact.title} />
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
      <div className="viewer-caption">
        <strong>{artifact.title}</strong>
        <span>{artifact.archiveCitation || artifact.summary}</span>
      </div>
      <div className="viewer-zoom">
        <button type="button" onClick={() => setZoom((value) => Math.max(0.5, value - 0.15))} aria-label="Zoom out">
          −
        </button>
        <span>{Math.round(zoom * 100)}%</span>
        <button type="button" onClick={() => setZoom((value) => Math.min(3, value + 0.15))} aria-label="Zoom in">
          +
        </button>
      </div>
      {infoOpen ? (
        <aside className="viewer-info">
          <p className="eyebrow">
            {artifact.date ?? "Undated"}
            {artifact.location ? ` · ${artifact.location}` : ""}
          </p>
          <h2>{artifact.title}</h2>
          <p>{artifact.summary}</p>
          <h3>Observations</h3>
          {artifact.observations.length === 0 ? <p className="muted">No separate observations are recorded.</p> : null}
          <ul>
            {artifact.observations.map((observation) => (
              <li key={observation}>{observation}</li>
            ))}
          </ul>
          <div className="parsed-head">
            <h3>Parsed text</h3>
            <div className="lang-toggle">
              <button type="button" className={textMode === "parsed" ? "is-active" : ""} onClick={() => setTextMode("parsed")}>
                English
              </button>
              <button type="button" className={textMode === "original" ? "is-active" : ""} onClick={() => setTextMode("original")}>
                {artifact.originalLanguage || "Original"}
              </button>
            </div>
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
