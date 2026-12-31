import { useState } from "react";
import { Button, Col, Form, InputGroup, Row, Spinner } from "react-bootstrap";
import { nextFullHour } from "../../utils/format";
import PlaceInput from "./PlaceInput";
import { EXAMPLE_TRIPS } from "./exampleTrips";

const INTERVALS = [10, 25, 50];
const MAX_LOAD_LB = 80000;
const BROWSER_TIMEZONE = Intl.DateTimeFormat().resolvedOptions().timeZone;

const INITIAL_FORM = {
  origin: null,
  destination: null,
  departure: nextFullHour(BROWSER_TIMEZONE),
  loadWeight: 42000,
  interval: 25,
  includeRests: true,
};

export default function TripForm({ loading, fieldErrors, onPlanTrip }) {
  const [form, setForm] = useState(INITIAL_FORM);
  const [departureEdited, setDepartureEdited] = useState(false);
  const [missingPlaces, setMissingPlaces] = useState({});

  const setField = (name, value) => setForm((prevForm) => ({ ...prevForm, [name]: value }));

  const departureFor = (origin) =>
    origin && !departureEdited ? nextFullHour(origin.timezone) : form.departure;

  const handleOriginSelect = (origin) =>
    setForm({ ...form, origin, departure: departureFor(origin) });

  const handleDepartureChange = (e) => {
    setDepartureEdited(true);
    setField("departure", e.target.value);
  };

  const handleExampleClick = ({ origin, destination }) => {
    const exampleForm = { ...form, origin, destination, departure: departureFor(origin) };
    setForm(exampleForm);
    setMissingPlaces({});
    onPlanTrip(exampleForm);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const missing = {};
    if (!form.origin) missing.origin = "Choose a place from the list.";
    if (!form.destination) missing.destination = "Choose a place from the list.";
    setMissingPlaces(missing);
    if (Object.keys(missing).length) return;

    onPlanTrip({ ...form, loadWeight: Number(form.loadWeight) });
  };

  const errorFor = (name) => (form[name] ? fieldErrors[name] : missingPlaces[name]);

  return (
    <Form onSubmit={handleSubmit} noValidate className="trip-form">
      <PlaceInput
        label="Origin"
        placeholder="City, address or ZIP"
        place={form.origin}
        error={errorFor("origin")}
        onSelect={handleOriginSelect}
      />
      <PlaceInput
        label="Destination"
        placeholder="City, address or ZIP"
        place={form.destination}
        error={errorFor("destination")}
        onSelect={(destination) => setField("destination", destination)}
      />

      <Row className="g-2">
        <Col xs={7}>
          <Form.Group controlId="departure">
            <Form.Label>Departure (origin time)</Form.Label>
            <Form.Control
              type="datetime-local"
              value={form.departure}
              onChange={handleDepartureChange}
              isInvalid={!!fieldErrors.departure}
            />
            <Form.Control.Feedback type="invalid">{fieldErrors.departure}</Form.Control.Feedback>
          </Form.Group>
        </Col>
        <Col xs={5}>
          <Form.Group controlId="load-weight">
            <Form.Label>Load weight</Form.Label>
            <InputGroup hasValidation>
              <Form.Control
                type="number"
                min="0"
                max={MAX_LOAD_LB}
                step="500"
                value={form.loadWeight}
                onChange={(e) => setField("loadWeight", e.target.value)}
                isInvalid={!!fieldErrors.load_weight}
              />
              <InputGroup.Text>lb</InputGroup.Text>
              <Form.Control.Feedback type="invalid">
                {fieldErrors.load_weight}
              </Form.Control.Feedback>
            </InputGroup>
          </Form.Group>
        </Col>
      </Row>

      <div className="trip-options">
        <fieldset>
          <legend className="form-label">Check weather every</legend>
          <div className="btn-group btn-group-sm" role="group">
            {INTERVALS.map((interval) => (
              <Button
                key={interval}
                variant={form.interval === interval ? "primary" : "outline-primary"}
                aria-pressed={form.interval === interval}
                onClick={() => setField("interval", interval)}
              >
                {interval} mi
              </Button>
            ))}
          </div>
        </fieldset>
        <Form.Check
          type="switch"
          id="include-rests"
          label="Legal rest breaks"
          title="30 min after 8 h of driving, 10 h after 11 h of driving"
          checked={form.includeRests}
          onChange={(e) => setField("includeRests", e.target.checked)}
        />
      </div>

      <Button type="submit" className="w-100" disabled={loading}>
        {loading ? (
          <>
            <Spinner size="sm" className="me-2" />
            Checking routes and weather...
          </>
        ) : (
          "Find the safest route"
        )}
      </Button>

      <div className="examples">
        <span>Try</span>
        {EXAMPLE_TRIPS.map((example) => (
          <Button
            key={example.name}
            variant="link"
            size="sm"
            disabled={loading}
            onClick={() => handleExampleClick(example)}
          >
            {example.name}
          </Button>
        ))}
      </div>
    </Form>
  );
}
