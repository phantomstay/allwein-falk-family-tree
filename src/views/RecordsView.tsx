import { useMemo, useState } from "react";
import { displayName } from "../lib/family";
import { filterSources, RECORD_CATEGORIES, type RecordCategory } from "../lib/records";
import { safeHttpUrl } from "../lib/family";
import type { Dataset, Person } from "../types";

interface RecordsViewProps {
  dataset: Dataset;
  visibleIds: Set<string> | null;
  onSelect: (person: Person) => void;
}

export function RecordsView({ dataset, visibleIds, onSelect }: RecordsViewProps) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<RecordCategory | "all">("all");
  const rows = useMemo(() => filterSources(dataset, query, category, visibleIds), [category, dataset, query, visibleIds]);

  return (
    <div className="records-view">
      <div className="records-toolbar">
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search sources, citations, and ancestors" aria-label="Search records" />
        <div className="inline-pills">
          <button type="button" className={category === "all" ? "is-active" : ""} onClick={() => setCategory("all")}>
            All
          </button>
          {RECORD_CATEGORIES.map((item) => (
            <button key={item} type="button" className={category === item ? "is-active" : ""} onClick={() => setCategory(item)}>
              {item}
            </button>
          ))}
        </div>
      </div>
      <p className="records-count">{rows.length} records</p>
      <ul className="records-list">
        {rows.map(({ source, category: sourceCategory, people }) => {
          const href = safeHttpUrl(source.url);
          return (
            <li key={source.id}>
              <p className="eyebrow">{sourceCategory}</p>
              <h2>{source.title}</h2>
              <p>{source.citation}</p>
              {href ? (
                <a href={href} target="_blank" rel="noreferrer">
                  Open source
                </a>
              ) : (
                <span className="muted">Family-provided record</span>
              )}
              <div className="pill-row">
                {people.map((person) => (
                  <button key={person.id} type="button" className="person-pill" onClick={() => onSelect(person)}>
                    {displayName(person)}
                  </button>
                ))}
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
