import { useEffect, useState } from "react";
import type { Artifact, Dataset, Person } from "../types";
import { isDataset } from "../lib/store";

type Mode = "menu" | "person" | "note" | "artifact";

interface AddModalProps {
  dataset: Dataset;
  onClose: () => void;
  onAddPerson: (person: Person) => void;
  onAddNote: (personId: string, text: string) => void;
  onAddArtifact: (artifact: Artifact) => void;
  onImport: (dataset: Dataset) => void;
  onExport: () => void;
  onReset: () => void;
}

export function AddModal({
  dataset,
  onClose,
  onAddPerson,
  onAddNote,
  onAddArtifact,
  onImport,
  onExport,
  onReset,
}: AddModalProps) {
  const [mode, setMode] = useState<Mode>("menu");
  const [name, setName] = useState("");
  const [birthDate, setBirthDate] = useState("");
  const [birthPlace, setBirthPlace] = useState("");
  const [bio, setBio] = useState("");
  const [notePerson, setNotePerson] = useState(dataset.people[0]?.id ?? "");
  const [note, setNote] = useState("");
  const [artifactTitle, setArtifactTitle] = useState("");
  const [artifactDate, setArtifactDate] = useState("");
  const [artifactText, setArtifactText] = useState("");
  const [artifactImage, setArtifactImage] = useState<string | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="add-modal" onClick={(event) => event.stopPropagation()} role="dialog" aria-label="Add to the family archive">
        <div className="panel-toolbar">
          <h2>{mode === "menu" ? "Family archive" : mode === "person" ? "Add a person" : mode === "note" ? "Add a note" : "Add an artifact"}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            ×
          </button>
        </div>
        {mode === "menu" ? (
          <div className="add-menu">
            <button type="button" onClick={() => setMode("person")}>
              Add a person
            </button>
            <button type="button" onClick={() => setMode("note")}>
              Add a note
            </button>
            <button type="button" onClick={() => setMode("artifact")}>
              Add an artifact
            </button>
            <button type="button" onClick={onExport}>
              Export JSON
            </button>
            <label className="file-btn">
              Import JSON
              <input
                type="file"
                accept="application/json"
                onChange={async (event) => {
                  const file = event.target.files?.[0];
                  if (!file) return;
                  try {
                    const parsed: unknown = JSON.parse(await file.text());
                    if (!isDataset(parsed)) {
                      setError("That file is not a family dataset.");
                      return;
                    }
                    onImport(parsed);
                    onClose();
                  } catch {
                    setError("The JSON file could not be read.");
                  }
                }}
              />
            </label>
            <button type="button" className="text-btn" onClick={onReset}>
              Restore the verified record
            </button>
            {error ? <p className="form-error">{error}</p> : null}
          </div>
        ) : null}

        {mode === "person" ? (
          <form
            className="stack-form"
            onSubmit={(event) => {
              event.preventDefault();
              if (!name.trim()) return;
              const id = `p-added-${Date.now()}`;
              onAddPerson({
                id,
                name: name.trim(),
                maidenName: null,
                birthDate: birthDate.trim() || null,
                birthPlace: birthPlace.trim() || null,
                deathDate: null,
                deathPlace: null,
                generation: 0,
                ahnenNumber: null,
                ahnenNumbers: [],
                parentIds: [],
                spouseIds: [],
                branch: "family",
                confidence: "family-added",
                living: true,
                bio: bio.trim(),
                lifeEvents: [],
                sourceIds: [],
                artifactIds: [],
                notes: "Added by the family.",
                familyAdded: true,
              });
              onClose();
            }}
          >
            <label>
              Name
              <input value={name} onChange={(event) => setName(event.target.value)} required />
            </label>
            <label>
              Birth date
              <input value={birthDate} onChange={(event) => setBirthDate(event.target.value)} />
            </label>
            <label>
              Birth place
              <input value={birthPlace} onChange={(event) => setBirthPlace(event.target.value)} />
            </label>
            <label>
              Note
              <textarea value={bio} onChange={(event) => setBio(event.target.value)} rows={3} />
            </label>
            <button type="submit" className="solid-btn">
              Save person
            </button>
          </form>
        ) : null}

        {mode === "note" ? (
          <form
            className="stack-form"
            onSubmit={(event) => {
              event.preventDefault();
              if (!note.trim() || !notePerson) return;
              onAddNote(notePerson, note.trim());
              onClose();
            }}
          >
            <label>
              Person
              <select value={notePerson} onChange={(event) => setNotePerson(event.target.value)}>
                {dataset.people.map((person) => (
                  <option key={person.id} value={person.id}>
                    {person.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Note
              <textarea value={note} onChange={(event) => setNote(event.target.value)} rows={4} required />
            </label>
            <button type="submit" className="solid-btn">
              Save note
            </button>
          </form>
        ) : null}

        {mode === "artifact" ? (
          <form
            className="stack-form"
            onSubmit={(event) => {
              event.preventDefault();
              if (!artifactTitle.trim()) return;
              onAddArtifact({
                id: `art-added-${Date.now()}`,
                title: artifactTitle.trim(),
                date: artifactDate.trim() || null,
                year: null,
                type: "family-note",
                location: null,
                archiveCitation: "Added by the family.",
                sourceUrl: null,
                localImagePath: null,
                summary: artifactText.trim() || artifactTitle.trim(),
                observations: [],
                originalLanguage: "English",
                originalText: artifactText.trim() || null,
                parsedEnglishText: artifactText.trim() || null,
                personIds: [],
                sourceIds: [],
                familyAdded: true,
                imageDataUrl: artifactImage,
              });
              onClose();
            }}
          >
            <label>
              Title
              <input value={artifactTitle} onChange={(event) => setArtifactTitle(event.target.value)} required />
            </label>
            <label>
              Date
              <input value={artifactDate} onChange={(event) => setArtifactDate(event.target.value)} />
            </label>
            <label>
              Text
              <textarea value={artifactText} onChange={(event) => setArtifactText(event.target.value)} rows={4} />
            </label>
            <label>
              Image
              <input
                type="file"
                accept="image/*"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (!file) return;
                  if (file.size > 1_500_000) {
                    setError("Please choose an image smaller than 1.5 MB.");
                    return;
                  }
                  const reader = new FileReader();
                  reader.onload = () => setArtifactImage(typeof reader.result === "string" ? reader.result : null);
                  reader.readAsDataURL(file);
                }}
              />
            </label>
            {error ? <p className="form-error">{error}</p> : null}
            <button type="submit" className="solid-btn">
              Save artifact
            </button>
          </form>
        ) : null}
      </div>
    </div>
  );
}
