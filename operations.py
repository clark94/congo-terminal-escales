"""Simulation déterministe de la file des navires à partir de valeurs saisies."""
from datetime import timedelta
import pandas as pd
import math

def simulate_berths(calls, berth_count):
    """FCFS, identical berths, no travel, restrictions or stochastic disruptions."""
    if berth_count<1:raise ValueError('Au moins un poste à quai est requis.')
    if not isinstance(berth_count, int):raise ValueError('Le nombre de postes doit être entier.')
    for call in calls:
        if pd.isna(call['arrival']) or not math.isfinite(float(call['duration'])) or float(call['duration']) <= 0:
            raise ValueError('Arrivée valide et durée finie positive requises.')
    slots=[None]*berth_count;results=[]
    for c in sorted(calls,key=lambda x:(x['arrival'],x['name'])):
        idx=min(range(berth_count),key=lambda j:max(slots[j] or c['arrival'],c['arrival']))
        begin=max(slots[idx] or c['arrival'],c['arrival'])
        finish=begin+timedelta(hours=float(c['duration']))
        slots[idx]=finish
        results.append({'Navire':c['name'],'Arrivée prévue':c['arrival'],'Poste simulé':idx+1,'Début simulé':begin,'Fin simulée':finish,'Attente simulée (h)':round((begin-c['arrival']).total_seconds()/3600,2),'Durée saisie (h)':c['duration']})
    return pd.DataFrame(results)

