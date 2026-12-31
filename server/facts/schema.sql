-- One row per player's random number and day. body is the text as it came in,
-- after worker.js checked every field of it. No address, no time of day.
CREATE TABLE IF NOT EXISTS facts (
    number TEXT NOT NULL,
    day TEXT NOT NULL,
    body TEXT NOT NULL,
    PRIMARY KEY (number, day)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS facts_day ON facts (day);
