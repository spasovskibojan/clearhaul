import { useEffect, useId, useState } from "react";
import { Form, ListGroup } from "react-bootstrap";
import { searchPlaces } from "../../api/trips";

const MIN_QUERY_LENGTH = 3;
const DEBOUNCE_MS = 250;

export default function PlaceInput({ label, placeholder, place, error, onSelect }) {
  const id = useId();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState([]);
  const [activeIndex, setActiveIndex] = useState(0);
  const [status, setStatus] = useState("idle");
  const isOpen = status === "open" || status === "failed";

  useEffect(() => {
    if (query.trim().length < MIN_QUERY_LENGTH) return;

    const controller = new AbortController();
    const timeoutId = setTimeout(async () => {
      try {
        setResults(await searchPlaces(query.trim(), controller.signal));
        setActiveIndex(0);
        setStatus("open");
      } catch {
        if (!controller.signal.aborted) setStatus("failed");
      }
    }, DEBOUNCE_MS);

    return () => {
      clearTimeout(timeoutId);
      controller.abort();
    };
  }, [query]);

  const handleChange = (e) => {
    setQuery(e.target.value);
    setResults([]);
    setStatus("idle");
    onSelect(null);
  };

  const handleSelect = (result) => {
    setQuery("");
    setStatus("idle");
    onSelect(result);
  };

  const handleKeyDown = (e) => {
    if (!isOpen) return;
    if (e.key === "Escape") setStatus("idle");
    if (!results.length) return;

    if (e.key === "Enter") {
      e.preventDefault();
      handleSelect(results[activeIndex]);
    } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const direction = e.key === "ArrowDown" ? 1 : -1;
      setActiveIndex((activeIndex + direction + results.length) % results.length);
    }
  };

  return (
    <Form.Group className="place-input" controlId={id}>
      <Form.Label>{label}</Form.Label>
      <Form.Control
        value={place?.label ?? query}
        placeholder={placeholder}
        autoComplete="off"
        role="combobox"
        aria-expanded={isOpen}
        aria-controls={`${id}-results`}
        aria-activedescendant={isOpen && results.length ? `${id}-${activeIndex}` : undefined}
        isInvalid={!!error}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        onBlur={() => setStatus("idle")}
      />
      <Form.Control.Feedback type="invalid">{error}</Form.Control.Feedback>

      {isOpen && (
        <ListGroup id={`${id}-results`} role="listbox" className="place-results">
          {results.map((result, index) => (
            <ListGroup.Item
              key={result.label}
              id={`${id}-${index}`}
              role="option"
              aria-selected={index === activeIndex}
              active={index === activeIndex}
              onMouseMove={() => setActiveIndex(index)}
              onMouseDown={() => handleSelect(result)}
            >
              {result.label}
            </ListGroup.Item>
          ))}
          {!results.length && (
            <ListGroup.Item className="text-muted">
              {status === "failed" ? "Search is not responding" : "No places found"}
            </ListGroup.Item>
          )}
        </ListGroup>
      )}
    </Form.Group>
  );
}
