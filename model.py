from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

CATS = ['Type Navire', 'Quai', 'LineOP']
NUMS = ['Moves', 'Semaine']
FEATURES = CATS + NUMS
TARGET = 'DureeOps'

def clean(df):
    df = df.copy()
    df['date'] = pd.to_datetime(df['Mois'].astype(str) + '-01', errors='coerce')
    for c in NUMS + [TARGET, 'DureeCall', 'NetProd']:
        df[c] = pd.to_numeric(df[c], errors='coerce')
    for c in CATS:
        df[c] = df[c].fillna('Inconnu').astype(str).str.strip()
    return df

def fit_evaluate(df):
    valid = df.dropna(subset=['date', TARGET, 'Moves']).query('DureeOps > 0 and Moves > 0').sort_values(['date', 'Escale']).copy()
    if len(valid) < 100: raise ValueError('Au moins 100 escales complètes sont nécessaires.')
    # The last 20% of calendar months are held out; no same-month leakage.
    months = sorted(valid['date'].unique())
    if len(months) < 5:
        raise ValueError('Au moins cinq mois distincts sont nécessaires.')
    split = months[min(len(months)-1, max(2, int(len(months)*.8)))]
    train, test = valid[valid.date < split], valid[valid.date >= split]
    if len(train) < 50 or len(test) < 20: raise ValueError('Périodes insuffisantes pour évaluer le modèle.')
    validation_split = months[max(1, int(len(months)*.6))]
    development = train[train.date < validation_split]
    validation = train[train.date >= validation_split]
    if len(development) < 30 or len(validation) < 20:
        raise ValueError('Périodes de sélection insuffisantes.')
    transformer = ColumnTransformer([
        ('categorical', Pipeline([('fill', SimpleImputer(strategy='most_frequent')), ('onehot', OneHotEncoder(handle_unknown='ignore', sparse_output=False))]), CATS),
        ('numeric', SimpleImputer(strategy='median'), NUMS),
    ])
    candidates = {
        'Gradient boosting': HistGradientBoostingRegressor(max_iter=180, max_leaf_nodes=15, l2_regularization=2, random_state=42),
        'Random Forest': RandomForestRegressor(n_estimators=180, min_samples_leaf=2, random_state=42, n_jobs=1),
    }
    rows = []
    predictions = {}
    for name, estimator in candidates.items():
        candidate = Pipeline([('transform', transformer), ('regressor', estimator)])
        start_fit = perf_counter()
        candidate.fit(development[FEATURES], development[TARGET])
        fit_seconds = perf_counter() - start_fit
        start_predict = perf_counter()
        candidate_pred = np.maximum(0, candidate.predict(validation[FEATURES]))
        predict_seconds = perf_counter() - start_predict
        predictions[name] = candidate_pred
        rows.append({'Modèle': name, 'MAE (h)': float(mean_absolute_error(validation[TARGET], candidate_pred)),
                     'RMSE (h)': float(np.sqrt(mean_squared_error(validation[TARGET], candidate_pred))),
                     'Entraînement (s)': fit_seconds, 'Prédiction validation (s)': predict_seconds,
                     'Escales entraînement': len(development), 'Escales validation': len(validation)})
    comparison = pd.DataFrame(rows).sort_values(['MAE (h)', 'RMSE (h)']).reset_index(drop=True)
    selected = comparison.iloc[0]['Modèle']
    width = float(np.quantile(np.abs(validation[TARGET].to_numpy()-predictions[selected]), .9))
    from sklearn.base import clone
    evaluated = Pipeline([('transform', clone(transformer)), ('regressor', clone(candidates[selected]))])
    evaluated.fit(train[FEATURES], train[TARGET])
    pred = np.maximum(0, evaluated.predict(test[FEATURES]))
    baseline = np.full(len(test), train[TARGET].median())
    residual = np.abs(test[TARGET].to_numpy()-pred)
    # Indicative width estimated on validation, never on final test.
    metrics = {'mae':mean_absolute_error(test[TARGET],pred), 'rmse':np.sqrt(mean_squared_error(test[TARGET],pred)), 'baseline_mae':mean_absolute_error(test[TARGET],baseline), 'p90_error':width, 'train':len(train),'test':len(test),'start':pd.Timestamp(split).strftime('%Y-%m'), 'selected':selected, 'comparison':comparison, 'selection_train':len(development), 'validation':len(validation), 'validation_start':pd.Timestamp(validation_split).strftime('%Y-%m'), 'interval_coverage_test':float(np.mean(residual <= width))}
    audit = test[['Mois','Escale','Type Navire','Quai','Moves',TARGET]].copy()
    audit['Prévision (h)']=pred.round(1)
    audit['Erreur absolue (h)']=residual.round(1)
    # Refit the chosen method on all historical data after the independent final temporal evaluation.
    model = Pipeline([('transform', transformer), ('regressor', candidates[selected])])
    model.fit(valid[FEATURES],valid[TARGET])
    return model,metrics,audit,valid
