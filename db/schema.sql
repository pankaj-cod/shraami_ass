-- PostgreSQL holds the facts that must be correct: who, when, which technician.
DROP TABLE IF EXISTS schedule, call_responses, waiting_list, visits, slots, technicians, customers CASCADE;

CREATE TABLE customers (
    id          INT PRIMARY KEY,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    language    TEXT NOT NULL CHECK (language IN ('en', 'hi')),
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE technicians (
    id   INT PRIMARY KEY,
    name TEXT NOT NULL
);

CREATE TABLE slots (
    id    TEXT PRIMARY KEY,            -- '09-11'
    label TEXT NOT NULL                -- '9 to 11 am'
);

CREATE TABLE visits (
    id         INT PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers,
    appliance  TEXT NOT NULL,
    visit_date DATE NOT NULL,
    status     TEXT NOT NULL DEFAULT 'booked'
               CHECK (status IN ('booked', 'confirmed', 'cancelled', 'on_hold', 'needs_new_date')),
    problem    TEXT,
    landmark   TEXT
);

CREATE TABLE waiting_list (
    id             INT PRIMARY KEY,
    customer_id    INT NOT NULL REFERENCES customers,
    appliance      TEXT NOT NULL,
    problem        TEXT NOT NULL,
    preferred_slots TEXT[] NOT NULL,
    joined_at      TIMESTAMPTZ NOT NULL,
    status         TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'scheduled'))
);

-- One row per dial attempt or key press, so nothing the customer did is lost.
CREATE TABLE call_responses (
    id         BIGSERIAL PRIMARY KEY,
    visit_id   INT NOT NULL REFERENCES visits,
    attempt    INT NOT NULL,
    raw_input  TEXT,                   -- NULL means nobody answered
    outcome    TEXT NOT NULL CHECK (outcome IN
               ('confirm', 'cancel', 'reschedule', 'wrong_key', 'no_answer', 'do_not_call', 'urgent')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- A row here means "this technician is taken for this slot". Freeing a slot deletes the row.
CREATE TABLE schedule (
    id            BIGSERIAL PRIMARY KEY,
    visit_date    DATE NOT NULL,
    slot_id       TEXT NOT NULL REFERENCES slots,
    technician_id INT NOT NULL REFERENCES technicians,
    visit_id      INT UNIQUE REFERENCES visits,
    waiting_id    INT UNIQUE REFERENCES waiting_list,
    status        TEXT NOT NULL DEFAULT 'booked'
                  CHECK (status IN ('booked', 'confirmed', 'on_hold', 'from_waiting_list')),
    reason        TEXT NOT NULL DEFAULT 'Original booking',
    CHECK (num_nonnulls(visit_id, waiting_id) = 1),
    -- The double-booking guarantee. Two writers can race; only one can win.
    CONSTRAINT one_job_per_technician_slot UNIQUE (visit_date, slot_id, technician_id)
);
