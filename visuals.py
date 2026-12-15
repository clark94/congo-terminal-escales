"""Standalone local JavaScript timeline; no CDN, telemetry or external request."""
import json
from pathlib import Path
import streamlit.components.v1 as components


def render_queue(frame):
    rows = []
    for _, row in frame.iterrows():
        rows.append({'name': str(row['Navire']), 'berth': int(row['Poste simulé']),
                     'arrival': row['Arrivée prévue'].isoformat(),
                     'start': row['Début simulé'].isoformat(), 'end': row['Fin simulée'].isoformat(),
                     'wait': float(row['Attente simulée (h)'])})
    payload = json.dumps(rows, ensure_ascii=False).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    template = (Path(__file__).parent / 'assets' / 'queue.html').read_text(encoding='utf-8')
    components.html(template.replace('__PAYLOAD__', payload), height=440, scrolling=True)
