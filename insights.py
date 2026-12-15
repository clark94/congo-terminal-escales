"""Retrospective validation and transparent planning aids; no yard prediction."""
import numpy as np
import pandas as pd


def error_segments(audit):
    frame = audit.copy()
    frame['Volume'] = pd.cut(frame['Moves'], bins=[-np.inf, 300, 800, np.inf], labels=['≤ 300', '301–800', '> 800'])
    frame['Durée'] = pd.cut(frame['DureeOps'], bins=[-np.inf, 24, 48, np.inf], labels=['≤ 24 h', '24–48 h', '> 48 h'])
    frame['Sous-estimation (h)'] = (frame['DureeOps'] - frame['Prévision (h)']).clip(lower=0)
    out = {}
    for key in ['Type Navire', 'Volume', 'Quai', 'Durée']:
        grouped = frame.groupby(key, observed=True, dropna=False).agg(
            Escales=('Escale', 'count'),
            **{'MAE (h)': ('Erreur absolue (h)', 'mean'),
               'Sous-estimation moyenne (h)': ('Sous-estimation (h)', 'mean')}
        ).reset_index()
        out[key] = grouped.round(2)
    return out, frame.sort_values('Erreur absolue (h)', ascending=False)


def version_audit(fixed):
    required = ['Création programme', 'Horodatage révision', 'Moves à la décision']
    present = [c for c in required if c in fixed.columns]
    return required, present


def window_check(predicted_hours, start, end):
    if pd.isna(start) or pd.isna(end) or end <= start:
        return None
    return (end-start).total_seconds()/3600 - predicted_hours


def yard_scenario(occupancy, capacity, arrivals, departures):
    if not all(np.isfinite(v) for v in [capacity, occupancy, arrivals, departures]) or capacity <= 0 or min(occupancy, arrivals, departures) < 0:
        raise ValueError('Capacité positive et volumes non négatifs requis.')
    if departures > occupancy + arrivals:
        raise ValueError('Les sorties dépassent le stock disponible et les entrées prévues.')
    future = occupancy + arrivals - departures
    return future, 100*future/capacity
