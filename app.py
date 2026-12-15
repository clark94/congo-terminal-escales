import io
import numpy as np
from datetime import datetime
import streamlit.components.v1 as components
from insights import error_segments, version_audit, window_check, yard_scenario
from operations import simulate_berths
from visuals import render_queue
import pandas as pd
import plotly.express as px
import streamlit as st
from model import clean,fit_evaluate,CATS,FEATURES
from fixed import read_fixed,join_calls

st.set_page_config(page_title='Congo Terminal | Pilotage des escales',page_icon='⚓',layout='wide')
st.markdown('''<style>
.stApp {background:linear-gradient(145deg,#edf4f8 0%,#f8fafc 55%,#e8f3f5 100%);color:#15263e}
h1,h2,h3 {color:#102d48;letter-spacing:-.025em}
[data-testid="stMetric"] {background:white;border:1px solid #dce8ee;border-radius:16px;padding:18px;box-shadow:0 6px 22px #14334b0b}
div.stButton button[kind="primary"],div.stDownloadButton button {background:#087e87;color:white;border:0;border-radius:10px}
[data-testid="stSidebar"] {background:#102d48} [data-testid="stSidebar"] * {color:#f4f9fa!important}
</style>''',unsafe_allow_html=True)
components.html('''<div style="font:600 13px system-ui;color:#137f8b;letter-spacing:.18em">CONGO TERMINAL  /  INTELLIGENCE OPÉRATIONNELLE <span id="clock" style="float:right;color:#557286"></span></div><script>function tick(){document.getElementById('clock').textContent=new Intl.DateTimeFormat('fr-FR',{dateStyle:'medium',timeStyle:'short'}).format(new Date())}tick();setInterval(tick,60000)</script>''',height=36)

st.title('⚓ Congo Terminal · Pilotage des escales')
st.caption('Analyse historique et aide à la planification avant escale · données chargées localement')
@st.cache_data(show_spinner=False)
def load(bytes_): return clean(pd.read_excel(io.BytesIO(bytes_),sheet_name='dataProdCall'))
@st.cache_resource(show_spinner='Entraînement du modèle…')
def train(combined): return fit_evaluate(combined)
with st.sidebar:
    st.header('Source opérationnelle')
    upload=st.file_uploader('Importer un nouvel export Excel',type='xlsx')
    st.caption('Feuille attendue : dataProdCall. Les données restent dans cette instance.')
    st.caption('Le suivi Fixed Berthing intégré est utilisé pour les mouvements prévus avant OPS.')
try:
    raw=upload.getvalue() if upload else open('data/escales.xlsx','rb').read()
    df=load(raw)
    required=['Mois','Escale','DureeOps']+FEATURES
    missing=[c for c in required if c not in df]
    if missing: st.error('Colonnes absentes : '+', '.join(missing)); st.stop()
    fixed=pd.read_csv('data/fixed_berthing_clean.csv',parse_dates=['Arrivée rade','Fenêtre début','RTB'])
    combined=join_calls(df,fixed)
    model,m,audit,valid=train(combined)
except Exception as exc:
    st.error(f'Chargement ou entraînement impossible : {exc}');st.stop()

tabs=st.tabs(['Vue opérationnelle','Préparer une escale','Fixed Berthing','Qualité et validation','Yard Strategy','Trajectoire du système','Simulation de la rade'])
with tabs[0]:
    months=sorted(df['Mois'].dropna().astype(str).unique())
    chosen=st.select_slider('Mois observé',options=months,value=months[-2] if len(months)>1 else months[-1])
    view=df[df.Mois.astype(str)==chosen]
    a,b,c,d=st.columns(4)
    a.metric('Escales',len(view));b.metric('Mouvements réalisés',f"{view['Moves'].sum():,.0f}")
    c.metric('Durée opérationnelle médiane',f"{view.DureeOps.median():.1f} h")
    d.metric('Productivité nette médiane',f"{view.NetProd.median():.1f}")
    monthly=df.groupby('Mois',as_index=False).agg(escales=('Escale','count'),duree_mediane=('DureeOps','median'))
    st.plotly_chart(px.line(monthly,x='Mois',y='duree_mediane',markers=True,title='Durée opérationnelle médiane par mois (heures)'),use_container_width=True)
    st.dataframe(view[['Escale','Navire','Type Navire','Quai','Moves','DureeOps','NetProd']].sort_values('DureeOps',ascending=False),use_container_width=True,hide_index=True)
    st.download_button('Exporter le tableau filtré (CSV)',view.to_csv(index=False).encode('utf-8-sig'),'escales_filtrees.csv','text/csv')
with tabs[1]:
    st.subheader('Estimation avant le début des opérations')
    st.info('Renseigner uniquement les informations connues avant l’escale. « Moves » désigne le volume planifié, qui peut différer des mouvements réalisés dans l’historique.')
    with st.form('forecast'):
        a,b,c=st.columns(3)
        vessel=a.selectbox('Type de navire',sorted(valid['Type Navire'].unique()))
        berth=b.selectbox('Quai',sorted(valid.Quai.unique()))
        line=c.selectbox('Opérateur / ligne',sorted(valid.LineOP.unique()))
        moves=a.number_input('Mouvements prévus',min_value=1,max_value=10000,value=800)
        week=b.number_input('Semaine de l’année',min_value=1,max_value=53,value=1)
        limit=c.number_input('Seuil de durée opérationnelle (heures)',min_value=1.0,max_value=500.0,value=48.0,step=1.0,help='Seuil de planification à confirmer avec les responsables opérationnels.')
        confirmed=st.checkbox('Je confirme que les mouvements indiqués étaient connus au moment de la décision')
        submitted=st.form_submit_button('Estimer la durée',type='primary')
    if submitted:
        if not confirmed:
            st.warning('Prévision exploratoire : la date et les versions du programme ne sont pas présentes dans le fichier. Confirmez la provenance avant de décider.'); st.stop()
        row=pd.DataFrame([{'Type Navire':vessel,'Quai':berth,'LineOP':line,'Moves':moves,'Semaine':week}])
        prediction=max(0,float(model.predict(row)[0]))
        left=max(0,prediction-m['p90_error']);right=prediction+m['p90_error']
        st.metric('Durée opérationnelle estimée',f'{prediction:.1f} h')
        if prediction >= limit:
            st.error(f'🔴 Alerte de planification : estimation supérieure au seuil de {limit:.0f} h de {prediction-limit:.1f} h. Vérifier la disponibilité du quai, des engins et des équipes avant de confirmer le planning.')
            alert='Dépassement prévu'
        elif right >= limit:
            st.warning(f'🟠 Vigilance : estimation inférieure au seuil de {limit:.0f} h, mais la plage indicative le dépasse. Vérifier les marges du planning.')
            alert='Dépassement possible'
        else:
            st.success(f'🟢 Aucun dépassement du seuil de {limit:.0f} h dans la plage indicative.')
            alert='Pas de dépassement indicatif'
        report=pd.DataFrame([{'Type navire':vessel,'Quai':berth,'Ligne':line,'Mouvements prévus':moves,'Semaine':week,'Prévision heures':round(prediction,1),'Borne basse indicative':round(left,1),'Borne haute indicative':round(right,1),'Seuil heures':limit,'Alerte':alert}])
        st.download_button('Exporter cette alerte (CSV)',report.to_csv(index=False).encode('utf-8-sig'),'alerte_planification.csv','text/csv')
        st.write(f'Plage indicative fondée sur le 90e percentile des erreurs de validation : **{left:.1f} à {right:.1f} h**. Cette plage n’est pas un intervalle de confiance garanti.')
        neighbors=valid[(valid['Type Navire']==vessel)&(valid.Quai==berth)&(valid.Moves.between(moves*.75,moves*1.25))]
        st.caption(f'{len(neighbors)} escales historiques de même type et quai avec ±25 % de mouvements. Vérifier les conditions opérationnelles avec le planificateur.')
        if len(neighbors)>=5: st.write(f'Durée médiane de ces escales comparables : **{neighbors.DureeOps.median():.1f} h**.')
with tabs[2]:
    st.subheader('Suivi Fixed Berthing')
    st.caption('Données descriptives : certains champs sont renseignés après les opérations et ne servent pas à la prédiction.')
    recent=fixed.sort_values('Arrivée rade',ascending=False)
    a,b,c=st.columns(3)
    a.metric('Escales dans le suivi',len(fixed))
    b.metric('Escales rapprochées',len(combined))
    c.metric('Mouvements prévus renseignés',int(fixed['Moves prévus'].notna().sum()))
    show=['Escale','Navire FB','Arrivée rade','Fenêtre début','Quai FB','Moves prévus','Occupation transbo-export TEUS','Respect accostage','Respect allocation yard','Observations']
    st.dataframe(recent[show].head(250),use_container_width=True,hide_index=True)
    st.download_button('Exporter le suivi rapproché (CSV)',combined[['Escale','Mois','Arrivée rade','Quai','Moves prévus','DureeOps','Occupation transbo-export TEUS']].to_csv(index=False).encode('utf-8-sig'),'escales_rapprochees.csv','text/csv')
with tabs[3]:
    a,b,c=st.columns(3)
    a.metric('Escales exploitables',m['train']+m['test']);b.metric('Erreur moyenne test',f"{m['mae']:.1f} h");c.metric('Référence médiane',f"{m['baseline_mae']:.1f} h")
    st.subheader('Sélection des modèles · validation chronologique')
    st.dataframe(m['comparison'].round(3),hide_index=True,use_container_width=True)
    st.caption(f"Modèle retenu selon la MAE, puis la RMSE : {m['selected']}. Temps de sélection mesurés lors du calcul initial, puis mis en cache. Le test final ne sert pas au choix du modèle.")
    st.caption(f"Test final indépendant sur les mois à partir de {m['start']} : {m['train']} escales d’entraînement, {m['test']} de test. RMSE : {m['rmse']:.1f} h. Erreur absolue au 90e percentile : {m['p90_error']:.1f} h. Le modèle utilisé ensuite est réentraîné sur toutes les escales complètes.")
    st.caption(f"Sélection : {m['selection_train']} escales d’apprentissage et {m['validation']} de validation à partir de {m['validation_start']}. Couverture indicative observée sur le test : {100*m['interval_coverage_test']:.1f} %.")
    st.dataframe(pd.DataFrame({'Contrôle':['Identifiants d’escale dupliqués','Durée opérationnelle manquante ou non positive','Mouvements manquants ou non positifs','Mois illisible'],'Lignes':[int(df.Escale.duplicated().sum()),int((df.DureeOps.isna()|(df.DureeOps<=0)).sum()),int((df.Moves.isna()|(df.Moves<=0)).sum()),int(df.date.isna().sum())]}),hide_index=True,use_container_width=True)
    st.download_button('Télécharger les prévisions de validation',audit.to_csv(index=False).encode('utf-8-sig'),'validation_escales.csv','text/csv')
    segments, worst = error_segments(audit)
    st.subheader('Fiabilité selon les situations · période de test')
    choice=st.selectbox('Découpage des erreurs',list(segments))
    st.dataframe(segments[choice],use_container_width=True,hide_index=True)
    st.caption('Groupes de faible effectif : interprétation prudente. Sous-estimation = durée réalisée supérieure à la prévision.')
    st.subheader('Escales les plus difficiles')
    st.dataframe(worst.head(20),use_container_width=True,hide_index=True)
    st.download_button('Exporter les erreurs détaillées',worst.to_csv(index=False).encode('utf-8-sig'),'erreurs_validation.csv','text/csv')
    required_versions,present_versions=version_audit(fixed)
    st.warning('Traçabilité des versions du programme : '+(', '.join(present_versions) if present_versions else 'aucun horodatage de création/révision ni photographie des mouvements à la décision')+'. La disponibilité historique des variables avant OPS reste à vérifier.')
    st.info('Modèle entraîné uniquement sur les escales rapprochées avec mouvements avant OPS ; les indicateurs calculés après opérations ne sont jamais utilisés comme variables prédictives.')
    st.warning('Les alertes de planification comparent une durée estimée à un seuil choisi ; elles ne mesurent pas une congestion. Le tableau apporte une arrivée sur rade, des fenêtres et une occupation Transbo-Export par ligne, mais ne contient ni série intrashift ni occupation détaillée du yard ni étiquettes fiables de congestion. Les prévisions à +30 min/+1 h et les véritables alertes de congestion ne sont pas validables avec ces données. Confirmer la définition métier, les seuils et les droits de diffusion avant usage interne.')

with tabs[4]:
    st.subheader('Yard Strategy · scénario saisi par le planificateur')
    st.caption('Calcul de capacité illustratif sur les valeurs saisies ; aucune occupation par bloc ni prévision de congestion n’est disponible dans les sources.')
    area=st.selectbox('Famille de conteneurs',['Dry','Reefer','Hazardous','OOG','Import','Export','Transbordement','Vides'])
    a,b,c,d=st.columns(4)
    capacity=a.number_input('Capacité de la zone (TEU)',min_value=1,value=1000)
    occupancy=b.number_input('Occupation actuelle (TEU)',min_value=0,value=600)
    arrivals=c.number_input('Entrées prévues (TEU)',min_value=0,value=200)
    departures=d.number_input('Sorties prévues (TEU)',min_value=0,value=100)
    try:
        future,rate=yard_scenario(occupancy,capacity,arrivals,departures)
    except ValueError as exc:
        st.error(str(exc))
        future,rate=float('nan'),float('nan')
    a,b=st.columns(2);a.metric('Occupation calculée',f'{future:,} TEU');b.metric('Taux calculé',f'{rate:.1f} %')
    if rate>100:st.error('Scénario au-delà de la capacité déclarée : vérifier les volumes et l’allocation avec le Yard.')
    else:st.info('Ce taux est un calcul de scénario. Il ne tient pas compte des emplacements, des règles de ségrégation ni de la cadence des équipements.')
    st.markdown('**Chaîne opérationnelle à analyser :** allocation → remaniements → cycles RTG → attente transport horizontal → cadence STS → durée navire → fenêtre Fixed Berthing. Cette chaîne décrit des dépendances possibles, sans attribution causale démontrée par les fichiers.')
    st.markdown('**Données nécessaires :** occupation horodatée par bloc, capacités utilisables, classes de conteneurs, mouvements prévus et réalisés, contraintes de compatibilité et disponibilité des équipements.')
with tabs[5]:
    st.subheader('Réalisé et conditions de développement')
    st.dataframe(pd.DataFrame([
        ['Durée opérationnelle','Modèle évalué','Validation chronologique et erreurs par segment'],
        ['Fixed Berthing','Suivi descriptif','Fenêtres et critères à valider avec exploitation'],
        ['Yard Strategy','Scénario manuel','Occupation et capacité horodatées par bloc requises'],
        ['Productivité STS / RTG','Non implémentée','Mesures par équipement et définition métier requises'],
        ['Navires en rade / simulation','Simulation FCFS disponible','Arrivées, dépendances, capacité et règles à formaliser'],
        ['Météo / vision / NLP','À étudier','Sources, droits et protocole métier nécessaires']
    ],columns=['Composant','État','Condition']),hide_index=True,use_container_width=True)
    st.subheader('Sécurisation des engagements Fixed Berthing')
    st.write('La durée estimée peut aider à vérifier la marge entre le début et la fin d’une fenêtre, sous réserve de confirmer le début réel des opérations et la définition contractuelle de la fenêtre. Elle ne prédit pas individuellement les six critères.')
    st.write('Critères à définir avec l’exploitation : twistlock non manuel, PROFORMA MOVES après opérations, date/heure d’accostage, Closing Date, crane split minimal et Yard Allocation.')
    st.caption('Les dates Fixed Berthing proviennent d’un suivi historique ; aucun calcul de marge contractuelle automatique n’est activé sans validation des définitions et des horaires disponibles à la décision.')

with tabs[6]:
    st.subheader('Navires en rade · simulation de file d’attente')
    st.caption('Simulation déterministe de postes identiques, premier arrivé premier servi. Les dates, durées et capacités ci-dessous sont saisies ; ce ne sont pas des prédictions de l’attente réelle.')
    berth_count=st.number_input('Nombre de postes disponibles',min_value=1,max_value=20,value=2)
    sample=pd.DataFrame({'Navire':['Navire A','Navire B','Navire C'],'Arrivée prévue':['2026-12-12 08:00','2026-12-12 09:00','2026-12-12 12:00'],'Durée prévue (h)':[24.,18.,30.]})
    edited=st.data_editor(sample,num_rows='dynamic',hide_index=True,use_container_width=True,key='queue_input')
    if st.button('Simuler les postes',type='primary'):
        try:
            calls=[]
            for i,row in edited.iterrows():
                arrival=pd.to_datetime(row['Arrivée prévue'],errors='raise')
                hours=float(row['Durée prévue (h)'])
                if pd.isna(arrival) or not np.isfinite(hours) or hours<=0:raise ValueError('Dates et durées positives obligatoires.')
                calls.append({'name':str(row['Navire']),'arrival':arrival.to_pydatetime(),'duration':hours})
            if not calls:raise ValueError('Ajouter au moins un navire.')
            simulation=simulate_berths(calls,int(berth_count))
            st.session_state['rade_result']=simulation
            st.dataframe(simulation,hide_index=True,use_container_width=True)
            render_queue(simulation)
            st.download_button('Exporter le scénario',simulation.to_csv(index=False).encode('utf-8-sig'),'simulation_rade.csv','text/csv')
        except (ValueError,TypeError,KeyError) as exc:st.error(f'Scénario invalide : {exc}')
    if 'rade_result' in st.session_state and not st.session_state.get('_unused', False):
        st.caption('Dernier scénario calculé — relancer la simulation après modification des entrées.')
        st.download_button('Télécharger le dernier scénario CSV',st.session_state['rade_result'].to_csv(index=False).encode('utf-8-sig'),'rade.csv','text/csv',key='saved_rade')
    st.info('Pour prévoir la rade avec des données réelles : horaires d’arrivée et d’accostage, postes compatibles, durées de service disponibles à la décision, priorités et indisponibilités horodatées.')

