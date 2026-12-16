CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    age INTEGER NOT NULL,
    sex TEXT NOT NULL,
    height_cm REAL NOT NULL,
    weight_kg REAL NOT NULL,
    bmi REAL NOT NULL,
    smoking TEXT NOT NULL,
    activity TEXT NOT NULL,
    diet TEXT NOT NULL,
    systolic INTEGER,
    diastolic INTEGER,
    stress INTEGER NOT NULL,
    attention_count INTEGER NOT NULL,
    improve_count INTEGER NOT NULL,
    ml_band TEXT,
    result_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_assessments_client
    ON assessments (client_id, created_at);