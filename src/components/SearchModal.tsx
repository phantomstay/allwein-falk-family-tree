import { useEffect, useMemo, useState } from "react";
import { ConfidenceBadge } from "./ConfidenceBadge";
import type { Dataset } from "../types";
import { isMustRead, personById, searchDataset, type SearchHit } from "../lib/family";

interface SearchModalProps {
  dataset: Dataset;
  onClose: () => void;
  onChoose: (hit: SearchHit) => void;
}

export function SearchModal({ dataset, onClose, onChoose }: SearchModalProps) {
  const [query, setQuery] = useState("");
  const hits = useMemo(() => searchDataset(dataset, query), [dataset, query]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="search-modal" onClick={(event) => event.stopPropagation()} role="dialog" aria-label="Search the family archive">
        <input
          autoFocus
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && hits[0]) onChoose(hits[0]);
          }}
          placeholder="Search names, maiden names, places, stories, and sources"
          aria-label="Search"
        />
        <ul>
          {query && hits.length === 0 ? <li className="muted">No matches in the verified record.</li> : null}
          {hits.map((hit) => {
            const person = hit.kind === "person" ? personById(dataset, hit.id) : undefined;
            return (
              <li key={`${hit.kind}-${hit.id}`} className="search-hit">
                <button type="button" className="search-hit-main" onClick={() => onChoose(hit)}>
                  <span>{hit.kind}</span>
                </button>
                <div className="search-title-row">
                  <button type="button" onClick={() => onChoose(hit)}>
                    <strong>{hit.title}</strong>
                  </button>
                  {person ? <ConfidenceBadge person={person} /> : null}
                  {person && isMustRead(person) ? <span className="badge must-read">Must-read</span> : null}
                </div>
                <button type="button" className="search-hit-main" onClick={() => onChoose(hit)}>
                  <em>{hit.detail}</em>
                </button>
              </li>
            );
          })}
        </ul>
      </div>
    </div>
  );
}
