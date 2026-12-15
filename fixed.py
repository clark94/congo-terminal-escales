"""Read the 29 relevant columns only; worksheets contain extensive formatting."""
from datetime import datetime
import openpyxl
import pandas as pd

FIELDS = ['Escale','Navire FB','Service FB','Armateur','Fenêtre début','Fenêtre fin','Arrivée rade','Documentation','NOR','Attente rade déclarée','Attente NOR','Crane split annoncé','Moves prévus','Occupation transbo-export TEUS','Respect moves avant','RTB','Quai FB','Moves réalisés FB','Productivité FB','Twistlock','Respect moves après','Respect accostage','Respect closing','Respect crane split','Respect allocation yard','Navire dans fenêtre','Responsable off time','Productivité minimale','Observations']

def read_fixed(path):
    wb=openpyxl.load_workbook(path,read_only=True,data_only=True)
    rows=[]
    for sheet in wb:
        if sheet.title=='FBW Proforma':continue
        for row in sheet.iter_rows(min_row=2,max_col=29,values_only=True):
            code=row[0]
            if isinstance(code,str) and 5<=len(code.strip())<=20 and code[:2].isdigit():
                rows.append(row[:29])
    df=pd.DataFrame(rows,columns=FIELDS)
    df['Escale']=df.Escale.str.strip()
    for name in ['Arrivée rade','Fenêtre début','RTB']:
        df[name]=pd.to_datetime(df[name],errors='coerce')
    for name in ['Moves prévus','Occupation transbo-export TEUS','Crane split annoncé']:
        df[name]=pd.to_numeric(df[name],errors='coerce')
    # Repeated monthly exports may include the same call. Keep the most complete record.
    df['_completeness']=df[['Arrivée rade','Moves prévus','Quai FB','RTB']].notna().sum(axis=1)
    df=df.sort_values('_completeness',ascending=False).drop_duplicates('Escale').drop(columns='_completeness')
    return df

def join_calls(operations,fixed):
    ops=operations.copy();ops['Escale']=ops['Escale'].astype(str).str.strip()
    merged=ops.merge(fixed,on='Escale',how='inner',validate='one_to_one')
    merged['Moves']=merged['Moves prévus']
    # Do not use any after-operations field as an input to the predictive model.
    merged['Quai']=merged['Quai FB'].fillna(merged['Quai'])
    merged['LineOP']=merged['Armateur'].fillna(merged['LineOP'])
    return merged
