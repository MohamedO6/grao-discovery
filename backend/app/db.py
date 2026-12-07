"""SQLite-backed demo state. Writes are atomic; API mutations are serialized."""
import json
import sqlite3
from app.config import DB_PATH
from app.schemas import Asset, Constraint, Document, RunLog, AgentTraceEvent
from app.scenario import seed_assets
from app.corpus_generator import generate_corpus, CORPUS
from app.pdf_parser import parse_pdf


def initial_state():
    directory = generate_corpus()
    documents = [parse_pdf(directory/d['filename'], **{k:v for k,v in d.items() if k not in ('filename','pages')}) for d in CORPUS]
    return dict(assets=seed_assets(), documents=documents, constraints=[], runs=[], traces=[], reviews=[], power_budget_kw=110.0, solar_enabled=False)


class Store:
    def __init__(self, path=DB_PATH):
        self.path = path
        self.state = None

    def connect(self):
        con = sqlite3.connect(self.path)
        con.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK (id=1), payload TEXT NOT NULL)')
        return con

    def load(self):
        with self.connect() as con:
            row = con.execute('SELECT payload FROM state WHERE id=1').fetchone()
        if row:
            state = json.loads(row[0])
            for key, model in [('assets',Asset),('documents',Document),('constraints',Constraint),('runs',RunLog),('traces',AgentTraceEvent)]:
                state[key] = [model.model_validate(v) for v in state[key]]
            self.state = state
        else:
            self.reset()
        return self.state

    def save(self):
        def encode(v):
            if hasattr(v, 'model_dump'):
                return v.model_dump(mode='json')
            raise TypeError(type(v).__name__)
        with self.connect() as con:
            con.execute('INSERT INTO state VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',
                        (json.dumps(self.state, default=encode),))

    def reset(self):
        self.state = initial_state()
        self.save()


store = Store()
